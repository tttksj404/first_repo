# -*- coding: utf-8 -*-
"""추리 문항의 ㄱ/ㄴ/ㄷ 라벨을 결정론적으로 셔플 — 정답 '조합 편향(ㄱㄷ 90%)' 교정.

원리(정답 내용 보존):
  - <보기>의 ㄱ/ㄴ/ㄷ 항목 '내용'을 순열 perm 으로 재배치한다.
  - 5지선다 각 보기의 기호집합({ㄱ,ㄷ} 등)도 같은 perm 으로 매핑 후 ㄱ<ㄴ<ㄷ 순 정렬해 다시 쓴다.
  - 정답은 '원래 정답이 가리키던 기호집합'을 perm 매핑한 새 집합과 일치하는 보기로 재지정.
  => "어떤 진술이 옳은가"(내용)는 그대로, 정답이 부여되는 라벨 조합만 분산.

검증 불변식(테스트에서 강제):
  1. 변환 후 정답 보기의 '기호집합' == perm(원래 정답 기호집합)
  2. <보기> 항목 집합(내용 3개)은 순서만 바뀌고 동일
  3. 5지선다 기호집합 멀티셋은 동일(라벨만 재기록)
"""
from __future__ import annotations
import hashlib, itertools, re

LABELS = "ㄱㄴㄷ"
PERMS = list(itertools.permutations(range(3)))  # 6가지


def _seed(s: str) -> int:
    return int(hashlib.sha256(s.encode("utf-8")).hexdigest(), 16)


def parse_boki_items(stem: str):
    """<보기> ... 에서 ㄱ. / ㄴ. / ㄷ. 항목 텍스트 3개 추출. (stem 전체 문자열 대상)
    반환: (prefix, {라벨:내용}, found) — found=False면 변환 불가 문항."""
    m = re.search(r"(<보기>)(.*)$", stem, re.S)
    if not m:
        return stem, None, False
    prefix = stem[:m.start(1)]
    body = m.group(2)
    # ㄱ. ... ㄴ. ... ㄷ. ... 분해
    parts = re.split(r"(ㄱ|ㄴ|ㄷ)\.\s*", body)
    # parts: ['', 'ㄱ', '내용', 'ㄴ', '내용', 'ㄷ', '내용']
    items = {}
    i = 1
    while i + 1 < len(parts):
        lab, txt = parts[i], parts[i + 1].strip()
        if lab in LABELS:
            items[lab] = txt
        i += 2
    if set(items) != set(LABELS):
        return stem, None, False
    return prefix, items, True


def symset(opt: str):
    """'ㄱ, ㄷ' -> frozenset({0,2}) ; 라벨 인덱스 집합."""
    return frozenset(LABELS.index(c) for c in opt if c in LABELS)


def set_to_opt(s):
    """frozenset({0,2}) -> 'ㄱ, ㄷ' (ㄱ<ㄴ<ㄷ 순)."""
    return ", ".join(LABELS[i] for i in sorted(s))


def shuffle_item(stem, opts, ans0, seedkey):
    """단일 추리 문항 라벨 셔플. 반환 (new_stem, new_opts, new_ans0, changed) 또는 변환불가 시 원본."""
    prefix, items, ok = parse_boki_items(stem)
    if not ok:
        return stem, opts, ans0, False
    # 5지선다가 모두 ㄱㄴㄷ 조합인지 확인
    opt_sets = [symset(o) for o in opts]
    if any(len(s) == 0 for s in opt_sets):
        return stem, opts, ans0, False

    rng = _seed(seedkey) % len(PERMS)
    perm = PERMS[rng]  # perm[old_index] = new_index
    if perm == (0, 1, 2):
        # 항등이면 다음 순열로 (편향 교정 목적이므로 가급적 변경)
        perm = PERMS[(rng + 1) % len(PERMS)]

    # 1) <보기> 항목 내용 재배치: 새 라벨 j 자리에는, perm[i]=j 인 옛 라벨 i 의 내용
    inv = {perm[i]: i for i in range(3)}  # new_index -> old_index
    new_items = {LABELS[j]: items[LABELS[inv[j]]] for j in range(3)}
    new_boki = "<보기> " + " ".join(f"{LABELS[j]}. {new_items[LABELS[j]]}" for j in range(3))
    new_stem = prefix + new_boki

    # 2) 각 보기 기호집합 매핑: old idx i -> new idx perm[i]
    def mapset(s):
        return frozenset(perm[i] for i in s)
    new_opt_sets = [mapset(s) for s in opt_sets]
    new_opts = [set_to_opt(s) for s in new_opt_sets]

    # 3) 정답 재지정: 원 정답집합을 매핑한 새 집합과 동일한 보기 인덱스
    target = mapset(opt_sets[ans0])
    new_ans0 = next((k for k, s in enumerate(new_opt_sets) if s == target), None)
    if new_ans0 is None:
        return stem, opts, ans0, False  # 안전: 매칭 실패 시 원본 유지

    # ── 불변식 검증 ──
    # (1) 정답이 가리키는 보기집합 == perm(원래 정답집합)
    assert new_opt_sets[new_ans0] == target
    # (2) <보기> 3개 항목 '내용'은 순서만 바뀌고 그대로 (정답 내용 보존의 근거)
    assert set(new_items.values()) == set(items.values())
    # (3) 5지선다 각 보기는 여전히 ㄱㄴㄷ 비공집합 조합이고 5개가 서로 달라야 함(중복/소실 금지).
    #     perm은 전단사라 매핑 후에도 5개 집합은 그대로 5개 서로 다른 집합으로 유지된다.
    assert len(new_opt_sets) == len(opts)
    assert all(len(s) >= 1 for s in new_opt_sets)
    assert len(set(new_opt_sets)) == len(set(opt_sets))   # 중복 안 생김(원래 distinct면 변환 후도 distinct)
    return new_stem, new_opts, new_ans0, True
