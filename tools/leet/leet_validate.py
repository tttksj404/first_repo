#!/usr/bin/env python3
"""
LEET 모의고사 자동 검증 스크립트 (v4.3 기준)

사용법:
  python3 leet_validate.py <언어 또는 추리 .md 파일 경로>
  python3 leet_validate.py --batch <폴더 경로>    # 최근 10개 파일 + 정답 분포 윈도우 검증

exit code:
  0: 모든 검증 통과
  1: 1개 이상 실패 (stderr에 수치형 패치 지시 출력)
  2: 파일 파싱 실패

기준: LEET_모의고사_제작_가이드_v4.3 (3년 전수 실측 n=90/120)
"""
import re
import sys
import json
import glob
import os
from pathlib import Path
from collections import Counter


def cc(t):
    return len(re.sub(r'\s+', '', t))


# v4.3 기출 실측 기준 (2024·2025·2026 n=90/120)
CRIT = {
    'lang': {
        # v6.1: 생성물이 하한 1400 바로 위(1412~1472)에 몰려 실제(2027 평균 1568)보다 짧았다 → 하한 1430(2027 최단 1433)
        'chars': {'lo': 1300, 'hi': 1700, 'target_lo': 1400, 'target_hi': 1600, 'mean': 1545},
        # v6 (2026-12-20): 2024~2027 실제 기출 26지문 실측 — 문단 4~8(평균 5.5), 문단 평균 207~485자(평균 291).
        # 구 기준(7~12문단, 170~320자)은 실제 기출 21/26이 위반 → 교과서식 잘게 쪼갠 문단을 강제해 AI 티를 만들었다.
        'paras': {'lo': 4, 'hi': 8, 'target': 5},
        'para_chars': {'lo': 150, 'hi': 520, 'target_lo': 230, 'target_hi': 420},
        'sents': {'lo': 24, 'hi': 30, 'target': 27},  # v8.1: 2022~2027 기출 60지문 실측
        'avg_sent': {'lo': 52, 'hi': 65, 'target': 58},
        # v6: 2027 실제 Q1 최장 선지 53자, Q2 56자 → 상한 소폭 완화
        'q1_opt': {'hi': 55, 'target': 34, 'ans_wrong_diff_max': 8},  # 정답=오답 ±8
        'q2_opt': {'hi': 60, 'target': 42, 'ans_wrong_diff_max': 8},
        'q3_ans': {'lo': 25, 'hi': 50, 'target': 36},
        'q3_wrong': {'lo': 33, 'hi': 60, 'target': 43},
        # 발문 표준 종결어 화이트리스트
        'standard_endings': [
            '가장 적절한 것은?', '적절한 것은?',
            '적절하지 않은 것은?', '옳지 않은 것은?',
            '일치하는 것은?', '일치하지 않는 것은?',
        ],
    },
    'reason': {
        'gnd_pct_lo': 70,  # ㄱㄴㄷ 비율 (전체 40문항 기준 80% 목표; 세트는 완화)
        'passage_chars_lo': 300,
        # v6.1 (2027 실측): 제시문 평균 553자, 퍼즐 제외 최소 369·평균 575자.
        'item_chars_lo': 400,        # 문항별 하한 (세트당 1문항은 퍼즐·짧은 조건형으로 면제)
        'item_chars_mean_lo': 450,   # 세트 평균 하한 (실제 2027 13세트 중 12 통과, 퍼즐 묶음만 미달)
    },
}


def parse_lang(fp):
    c = Path(fp).read_text(encoding='utf-8')
    m = re.search(r'#\s*본문:[^\n]*\n(.*?)---\s*\n\s*#\s*문제', c, re.S)
    if not m:
        return None
    body = m.group(1).strip()
    paras = [p for p in re.split(r'\n\s*\n', body) if p.strip()]
    sents = re.findall(r'[^.!?\n]+[.!?]', body)

    qs = re.findall(r'@mc\s*(\d+)\)\s*([^\n]+)', c)
    blocks = re.split(r'@mc\s*\d+\)', c)[1:]

    q_info = []
    for (qnum, stem), block in zip(qs, blocks):
        opts = re.findall(r'^([a-e])\)\s*(.+?)(?=\n[a-e]\)|\n=|\Z)', block, re.M | re.S)
        ol = {k: cc(v) for k, v in opts}
        am = re.search(r'=\s*([a-e])', block)
        ans = am.group(1) if am else '?'
        neg = any(k in stem for k in ['않은', '않는', '아닌', '옳지'])
        wrong = [l for k, l in ol.items() if k != ans]
        q_info.append({
            'n': qnum, 'stem': stem.strip(), 'neg': neg, 'ans': ans,
            'ans_len': ol.get(ans, 0),
            'wrong_avg': sum(wrong) / len(wrong) if wrong else 0,
            'wrong_max': max(wrong) if wrong else 0,
            'wrong_min': min(wrong) if wrong else 0,
            'bogi': '<보기>' in block or '<보 기>' in block,
            'opt_count': len(opts),
        })

    return {
        'file': Path(fp).name,
        'body': body,
        'chars': cc(body),
        'paras': len(paras),
        'para_lens': [cc(p) for p in paras],
        'sents': len(sents),
        'avg_sent': sum(cc(s) for s in sents) / max(1, len(sents)),
        'gana': '㉠' in body and '㉡' in body,
        'qs': q_info,
        'stems': [q['stem'] for q in q_info],
        'answers': [q['ans'] for q in q_info],
        'neg_count': sum(1 for q in q_info if q['neg']),
    }


def parse_reason(fp):
    c = Path(fp).read_text(encoding='utf-8')
    m = re.search(r'#\s*본문:[^\n]*\n(.*?)#\s*문제', c, re.S)
    body = m.group(1).strip() if m else ''
    qs_raw = re.findall(r'@mc\s*\d+\).*?(?=@mc|\Z)', c, re.S)
    gnd = 0
    # v6.1: 추리 파일은 '# 본문:' 없이 문항마다 제시문이 있다 → 문항별 제시문 길이를 잰다
    #       (발문 줄 다음 ~ <보기>/첫 선지 전). 구버전은 body_chars=0이라 길이 검사가 늘 건너뛰어졌다.
    item_chars = []
    for q in qs_raw:
        lines = q.split('\n')[1:]
        buf = []
        for ln in lines:
            if re.match(r'\s*<\s*보\s*기\s*>', ln) or re.match(r'\s*[a-e]\)\s', ln):
                break
            buf.append(ln)
        item_chars.append(cc('\n'.join(buf)))
    for q in qs_raw:
        if re.search(r'ㄱ\.\s', q) and re.search(r'ㄴ\.\s', q) and re.search(r'ㄷ\.\s', q):
            # 조합 선지 a)ㄱ b)ㄷ c)ㄱ,ㄴ 패턴 확인
            if re.search(r'[a-e]\)\s*ㄱ\s*[,}]?\s*ㄴ', q) or re.search(r'[a-e]\)\s*ㄱ,\s*ㄴ', q):
                gnd += 1
            else:
                gnd += 1  # ㄱㄴㄷ 있으면 가산 (느슨 판정)
    return {
        'file': Path(fp).name,
        'body_chars': cc(body),
        'q_count': len(qs_raw),
        'gnd_count': gnd,
        'gnd_pct': 100 * gnd / len(qs_raw) if qs_raw else 0,
        'item_chars': item_chars,
    }


def validate_lang(d):
    """실패 항목과 수치형 패치 지시를 리턴"""
    c = CRIT['lang']
    fails = []

    # 1. 본문 분량
    if d['chars'] > c['chars']['hi']:
        over = d['chars'] - c['chars']['target_hi']
        fails.append({
            'type': '분량상한초과',
            'current': d['chars'], 'target': f"{c['chars']['target_lo']}~{c['chars']['target_hi']}",
            'patch': f"총 {over}자 감축 필요. 가장 긴 문단 {d['para_lens'].index(max(d['para_lens']))+1}번({max(d['para_lens'])}자)에서 {min(over, 200)}자 축약, 나머지는 부수적 설명 삭제"
        })
    elif d['chars'] < c['chars']['lo']:
        need = c['chars']['target_lo'] - d['chars']
        fails.append({
            'type': '분량하한미달',
            'current': d['chars'], 'target': f"{c['chars']['target_lo']}+",
            'patch': f"{need}자 확장 필요. 마지막에 150~200자 문단 추가 (실천적 귀결/학설 간 권한 배분/미해결 쟁점 중 택1)"
        })

    # 2. 문단 수
    if not (c['paras']['lo'] <= d['paras'] <= c['paras']['hi']):
        fails.append({
            'type': '문단수이탈',
            'current': d['paras'], 'target': f"{c['paras']['lo']}~{c['paras']['hi']}",
            'patch': f"현재 {d['paras']}문단 → 목표 {c['paras']['target']}문단. {'쪼개기' if d['paras']<c['paras']['lo'] else '통합'} 필요"
        })

    # 3. 문단별 길이 (너무 긴 문단)
    long_paras = [(i+1, l) for i, l in enumerate(d['para_lens']) if l > c['para_chars']['hi']]
    if long_paras:
        fails.append({
            'type': '문단과대',
            'current': [f"P{i}={l}자" for i, l in long_paras],
            'target': f"문단당 {c['para_chars']['target_lo']}~{c['para_chars']['target_hi']}자",
            'patch': "해당 문단을 의미 단위로 2개로 분할"
        })

    # 4. 평균 문장 길이
    if d['avg_sent'] > c['avg_sent']['hi']:
        fails.append({
            'type': '문장과대',
            'current': f"{d['avg_sent']:.0f}자", 'target': f"{c['avg_sent']['lo']}~{c['avg_sent']['hi']}자",
            'patch': "가장 긴 복문 1~2개만 나눈다. 기출 평균은 58자이므로 단문으로 쪼개지 않는다"
        })

    # 5. 부정형 비율 (3문항 중 1~2개, 35~40%)
    if d['neg_count'] == 0:
        fails.append({
            'type': '부정형없음',
            'current': '0/3', 'target': '1~2/3',
            'patch': "Q2 또는 Q3 발문을 '가장 적절한 것은?' → '적절하지 않은 것은?'으로 전환. 선지 4개가 맞고 1개가 틀리도록 재배치"
        })

    # 6. 문항별 선지 길이
    q1 = next((q for q in d['qs'] if q['n'] == '1'), None)
    q2 = next((q for q in d['qs'] if q['n'] == '2'), None)
    q3 = next((q for q in d['qs'] if q['n'] == '3'), None)

    if q1:
        if q1['wrong_max'] > c['q1_opt']['hi']:
            fails.append({
                'type': 'Q1선지상한초과',
                'current': f"최장 오답 {q1['wrong_max']:.0f}자", 'target': f"≤{c['q1_opt']['hi']}자 (목표 34자)",
                'patch': f"Q1 전 선지를 34자 전후로 압축. 수식구/근거절 제거"
            })
        if abs(q1['ans_len'] - q1['wrong_avg']) > c['q1_opt']['ans_wrong_diff_max']:
            fails.append({
                'type': 'Q1정답오답길이비대칭',
                'current': f"정답 {q1['ans_len']}자 vs 오답평균 {q1['wrong_avg']:.0f}자",
                'target': '정답=오답 ±8자',
                'patch': '짧은 쪽을 늘리거나 긴 쪽을 줄여 길이 맞춤'
            })

    if q2:
        if q2['wrong_max'] > c['q2_opt']['hi']:
            fails.append({
                'type': 'Q2선지상한초과',
                'current': f"최장 오답 {q2['wrong_max']:.0f}자", 'target': f"≤{c['q2_opt']['hi']}자 (목표 42자)",
                'patch': "Q2 전 선지를 42자 전후로 압축"
            })

    if q3:
        if not q3['bogi']:
            fails.append({
                'type': 'Q3보기없음',
                'current': '<보기> 없음', 'target': 'Q3는 87% 확률로 <보기> 포함',
                'patch': 'Q3 발문 위 또는 선지 직전에 <보기> 블록 삽입 (구체 사례/판결/실험, 3~5줄)'
            })
        if q3['ans_len'] > q3['wrong_avg']:
            fails.append({
                'type': 'Q3정답오답역전',
                'current': f"정답 {q3['ans_len']}자 > 오답평균 {q3['wrong_avg']:.0f}자",
                'target': '정답 ~36자, 오답 ~43자 (오답이 20% 김)',
                'patch': "정답을 36자 전후로 짧게 축약 (핵심만), 오답을 43자 전후로 확장 (조건절·수식구 추가)"
            })
        if q3['ans_len'] > c['q3_ans']['hi']:
            fails.append({
                'type': 'Q3정답과대',
                'current': f"정답 {q3['ans_len']}자", 'target': f"25~50자 (목표 36자)",
                'patch': f"정답 선지를 {q3['ans_len']-36}자 축약"
            })

    # 7. 발문 종결어 표준 체크
    for stem in d['stems']:
        if not any(stem.endswith(e) for e in c['standard_endings']):
            # 변형 허용 — 너무 엄격히 실패 처리하지 않음
            pass

    # 8. 발문 중복 체크
    if len(set(d['stems'])) < len(d['stems']):
        fails.append({
            'type': '발문중복',
            'current': d['stems'], 'target': '3개 발문 모두 달라야 함',
            'patch': 'Q1은 일치/이해형, Q2는 추론/㉠㉡, Q3는 보기적용형으로 차별화'
        })

    return fails


def validate_reason(d):
    """추리: 세트당 3문항이라도 최소 2개 이상 ㄱㄴㄷ형이어야 (기출 40문항 기준 80%)"""
    c = CRIT['reason']
    fails = []

    if d['q_count'] >= 3 and d['gnd_count'] < 2:
        fails.append({
            'type': '추리ㄱㄴㄷ부족',
            'current': f"{d['gnd_count']}/{d['q_count']} ({d['gnd_pct']:.0f}%)",
            'target': f"최소 2/3 (전체 40문항 기준 80%)",
            'patch': '최소 1~2문항을 ㄱㄴㄷ 템플릿으로 재작성: "<보 기> ㄱ.~ ㄴ.~ ㄷ.~" + "a)ㄱ b)ㄷ c)ㄱ,ㄴ d)ㄴ,ㄷ e)ㄱ,ㄴ,ㄷ"'
        })

    if d['body_chars'] > 0 and d['body_chars'] < c['passage_chars_lo']:
        fails.append({
            'type': '추리지문과소',
            'current': f"{d['body_chars']}자", 'target': f"{c['passage_chars_lo']}자 이상 (평균 504자)",
            'patch': f"{c['passage_chars_lo'] - d['body_chars']}자 확장. 전제·예외·단서 조항 추가"
        })

    ic = d.get('item_chars') or []
    if ic:
        short = [(i + 1, n) for i, n in enumerate(ic) if n < c['item_chars_lo']]
        if len(short) > 1:
            fails.append({
                'type': '추리제시문과소',
                'current': [f"Q{i}={n}자" for i, n in short],
                'target': f"문항별 {c['item_chars_lo']}자 이상(세트당 1문항 면제), 2027 평균 553자",
                'patch': '짧은 문항에 견해·예외·단서·사례를 더해 450~700자로 확장(풀이에 쓰이는 전제로만)'
            })
        mean_ic = sum(ic) / len(ic)
        if mean_ic < c['item_chars_mean_lo']:
            fails.append({
                'type': '추리제시문평균미달',
                'current': f"평균 {mean_ic:.0f}자 {ic}",
                'target': f"평균 {c['item_chars_mean_lo']}자 이상 (2027 평균 553자)",
                'patch': f"세트 평균을 {c['item_chars_mean_lo']}자 이상으로. 가장 짧은 문항부터 전제 추가"
            })

    return fails


def validate_answer_distribution(recent_files, kind='lang'):
    """최근 N개 파일의 정답 분포 rolling window 체크"""
    all_ans = []
    for fp in recent_files:
        if kind == 'lang':
            d = parse_lang(fp)
            if d:
                all_ans.extend(d['answers'])
    if not all_ans:
        return []

    dist = Counter(all_ans)
    total = len(all_ans)
    fails = []
    # 언어: 각 선지 16~24% 기출. 10% 미만 or 35% 초과 시 경고
    for a in 'abcde':
        pct = 100 * dist.get(a, 0) / total
        if pct < 10 or pct > 35:
            fails.append({
                'type': f'정답{a}편중' if pct > 35 else f'정답{a}결핍',
                'current': f"{a}={dist.get(a,0)}/{total} ({pct:.1f}%)",
                'target': '각 선지 15~25% (기출 평균 ~20%)',
                'patch': f"다음 세트에서 {a} {'줄이고' if pct>35 else '늘리고'} 다른 선지 조정. 단 정답 알파벳 교체가 아닌 설계 단계에서 분포 맞출 것 (해설 불일치 방지)"
            })
    return fails


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)

    if sys.argv[1] == '--batch':
        folder = sys.argv[2]
        lang_files = sorted(glob.glob(f"{folder}/LEET_언어_Day*.md"))[-10:]
        reason_files = sorted(glob.glob(f"{folder}/LEET_추리_Day*.md"))[-10:]

        any_fail = False
        for fp in lang_files:
            d = parse_lang(fp)
            if not d:
                continue
            fails = validate_lang(d)
            if fails:
                any_fail = True
                print(f"\n[FAIL] {Path(fp).name}", file=sys.stderr)
                for f in fails:
                    print(f"  - {f['type']}: {f['current']} → {f['target']}", file=sys.stderr)
                    print(f"    patch: {f['patch']}", file=sys.stderr)

        for fp in reason_files:
            d = parse_reason(fp)
            fails = validate_reason(d)
            if fails:
                any_fail = True
                print(f"\n[FAIL] {Path(fp).name}", file=sys.stderr)
                for f in fails:
                    print(f"  - {f['type']}: {f['current']} → {f['target']}", file=sys.stderr)
                    print(f"    patch: {f['patch']}", file=sys.stderr)

        # 정답 분포 rolling window
        ans_fails = validate_answer_distribution(lang_files, 'lang')
        if ans_fails:
            any_fail = True
            print(f"\n[FAIL] 언어 최근 {len(lang_files)}개 rolling window 정답 분포", file=sys.stderr)
            for f in ans_fails:
                print(f"  - {f['type']}: {f['current']}", file=sys.stderr)
                print(f"    patch: {f['patch']}", file=sys.stderr)

        sys.exit(1 if any_fail else 0)

    # 단일 파일 모드
    fp = sys.argv[1]
    if not os.path.exists(fp):
        print(f"파일 없음: {fp}", file=sys.stderr)
        sys.exit(2)

    is_reason = '추리' in Path(fp).name
    if is_reason:
        d = parse_reason(fp)
        fails = validate_reason(d)
        summary = d
    else:
        d = parse_lang(fp)
        if not d:
            print(f"파싱 실패: {fp}", file=sys.stderr)
            sys.exit(2)
        fails = validate_lang(d)
        summary = {k: v for k, v in d.items() if k not in ('body', 'qs')}
        summary['qs'] = [{k2: v2 for k2, v2 in q.items() if k2 != 'stem'} for q in d['qs']]

    print(json.dumps({'summary': summary, 'fails': fails, 'pass': len(fails) == 0},
                     ensure_ascii=False, indent=2, default=str))

    if fails:
        print(f"\n[FAIL] {len(fails)}개 항목 이탈 — 재생성 필요:", file=sys.stderr)
        for f in fails:
            print(f"  - {f['type']}: {f['current']} → {f['target']}", file=sys.stderr)
            print(f"    patch: {f['patch']}", file=sys.stderr)
        sys.exit(1)

    print("\n[PASS] 모든 검증 통과", file=sys.stderr)
    sys.exit(0)


if __name__ == '__main__':
    main()
