# 넣은 쉼(완전 무음 0) 바로 앞 20ms에 말소리가 있는지 = 말머리가 잘린 자리
# 0인 표본이 0.1초(4410개) 넘게 이어진 구간을 바이트 검색으로 찾는다 — 표본마다 도는 반복문은 13분 영상에 98초가 걸렸다(통합1 2026-12-06).
# 판정은 그대로다: 그 구간 앞 882표본(20ms)의 RMS가 1000을 넘으면 말머리가 잘린 자리.
import sys,subprocess,array,math,re
v=sys.argv[1]
raw=subprocess.run(['ffmpeg','-v','error','-i',v,'-ac','1','-ar','44100','-f','s16le','-'],capture_output=True).stdout
d=array.array('h',raw[:len(raw)//2*2]); fr=44100; bad=[]; tot=0
for m in re.finditer(rb'\x00{8820,}',raw):
    a=(m.start()+1)//2; b=m.end()//2          # 표본 경계에 맞춘 0 구간 [a, b)
    if (b-a)/fr<0.1: continue
    tot+=1; w=d[max(0,a-882):a]; r=math.sqrt(sum(x*x for x in w)/max(1,len(w)))
    if r>1000: bad.append((round(a/fr,2),int(r)))
print('넣은 쉼',tot,'곳 · 앞이 말소리인 자리',len(bad)); print(bad[:40])
