#!/bin/zsh
# 한 폴더의 세트를 모든 검사에 넣는다. zsh check165.sh 폴더 세트id,세트id
PY=~/.cache/leet_venv/bin/python; L=~/.cache/leet_work/$1/chk; mkdir -p $L
$PY pick157.py $1 > $L/pick.txt 2>&1 & $PY object158.py $1 $2 > $L/obj.txt 2>&1 &
wait
$PY qual164.py $1:$2 > $L/qual.txt 2>&1 & $PY human165.py ours $1:$2 > $L/human.txt 2>&1 & $PY need163.py ~/.cache/leet_work/$1/cand.json > $L/need.txt 2>&1 &
wait
grep "^n" $L/pick.txt; echo "받아들인 이의:"; grep -E '^  [123] True' $L/obj.txt | cut -c1-500; grep -E '새는 곳: *[^ ]' $L/obj.txt | cut -c1-400; grep "^n" $L/qual.txt | cut -c1-260; grep "^n" $L/human.txt; grep 만든 $L/need.txt | cut -c1-120
