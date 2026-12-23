"""기출 PDF(2단 조판)를 단 순서대로 뽑아 세트(지문+문항)로 나눈다."""
import subprocess,re,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent
Y={2009:'j061',2010:'j062',2011:'j063',2012:'j064',2013:'j065',2014:'j066',2015:'j067',2016:'j068',2017:'j069',2018:'j070',2019:'j071',2020:'j072',2021:'j073',2024:'j077',2025:'j083',2026:'j078','2009예':'j079'}
def one(a):
    y,k=a; f=H/'pdf'/f'{k}_0.pdf'; i=subprocess.run(['pdfinfo',str(f)],capture_output=True,text=True).stdout; n=int(re.search(r'Pages:\s+(\d+)',i)[1]); w,h=[int(float(x)) for x in re.search(r'Page size:\s+([\d.]+) x ([\d.]+)',i).groups()]; o=[]
    for p in range(1,n+1):
        for x in(0,w//2): o.append('\f@@'+subprocess.run(['pdftotext','-f',str(p),'-l',str(p),'-x',str(x),'-y',str(int(h*.075)),'-W',str(w//2),'-H',str(int(h*.86)),'-layout',str(f),'-'],capture_output=True,text=True).stdout)
    t='\n'.join(o); (H/'col'/f'{y}.txt').write_text(t); return y,n,w,h,len(t),len(re.findall(r'①',t)),len(re.findall('다음 글을 읽고',t))
with ThreadPoolExecutor(6) as e:
    for r in e.map(one,Y.items()): print(r)
