import sys,re,pathlib
src,dst,pdf=sys.argv[1],sys.argv[2],sys.argv[3]
t=pathlib.Path(src).read_text(encoding='utf-8')
t=re.sub(r'^<!--.*?-->\s*','',t,flags=re.S)
t2=re.sub(r'드라이브 폴더 「HYD 듀엣 최종검토 자료 \(2026-12-14\)」의 `([^`]+)`',lambda m:pdf,t)
assert t2!=t or pdf=='-', 'pdf line not found'
t2=t2.rstrip()+'\n\n저장소는 /home/claude/hyd-iot-edu 에 있고, 위 경로는 모두 저장소 맨 위 기준이야.\n'
pathlib.Path(dst).write_text(t2,encoding='utf-8')
