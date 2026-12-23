"""제재 표시: L법 P철학윤리 H역사 S정치사회 E경제 N과학 T기술 A예술비평 | W문학작품 G고전번역(형식 통계에서 뺀다)"""
X='''2009:P T A E W N S S L W G P
2009예:L S T G W N P W A S N L
2010:E H N H W L S P G
2011:E P L E A S G
2012:G L S E L P W N A
2013:H E S P W N H N P L A
2014:E N P L A H H S W L T
2015:G E A N S A W P T L P
2016:L H A P N L A E N H
2017:L P W S E N G S P N L
2018:L H T A P L N P E S L
2019:L H T A P E P T S L
2020:L H N A E S P P N N
2021:T A P S H N L
2024:L T S P E A G N P L
2025:L A H L P E N P T A
2026:L T S H P E W P N H'''
D={a:b.split() for a,b in (l.split(':') for l in X.split('\n'))}
