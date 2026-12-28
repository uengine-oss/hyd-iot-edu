"""녹화에서 기다리는 곳만 빠르게 감아 짧은 영상으로 만든다. python plantcut.py <나올 mp4>"""
import glob, os, subprocess, sys
from pathlib import Path
FF = glob.glob(os.environ['LOCALAPPDATA'] + '/Microsoft/WinGet/Packages/Gyan.FFmpeg_*/ffmpeg-*/bin')[0]
IN = Path(__file__).resolve().parents[1].joinpath('robot/rec_plant/파일.txt').read_text(encoding='utf-8').strip()
토막 = [(4.5, 9.5, 1), (9.5, 22, 8), (22, 26, 1.6), (26, 33, 5), (33, 36, 1.5), (36, 45.5, 5), (45.5, 48.5, 1.5), (48.5, 60, 5), (60, 67, 1.4), (67, 79, 5), (79, 92, 1.3), (92, 101, 5), (101, 109, 1.4), (109, 112.5, 4), (112.5, 118, 1.2), (118, 122.5, 4), (122.5, 135.5, 1)]
n = len(토막); g = f'[0:v]split={n}' + ''.join(f'[s{i}]' for i in range(n)) + ';' + ''.join(f'[s{i}]trim={a}:{b},setpts=(PTS-STARTPTS)/{v}[t{i}];' for i, (a, b, v) in enumerate(토막)) + ''.join(f'[t{i}]' for i in range(n)) + f"concat=n={n},fps=30,drawtext=fontfile='C\\:/Windows/Fonts/malgunbd.ttf':text='기다리는 곳은 빠르게 감음 · 실제로는 2분':x=w-tw-22:y=18:fontsize=16:fontcolor=0x5b6880[v]"
subprocess.run([FF + '/ffmpeg', '-y', '-v', 'error', '-i', IN, '-filter_complex', g, '-map', '[v]', '-an', '-c:v', 'libx264', '-crf', '20', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', sys.argv[1]], check=True)
print(subprocess.run([FF + '/ffprobe', '-v', 'error', '-show_entries', 'format=duration,size', '-of', 'default=nw=1', sys.argv[1]], capture_output=True, text=True).stdout)
subprocess.run([FF + '/ffmpeg', '-y', '-v', 'error', '-i', sys.argv[1], '-vf', 'fps=1/7,scale=853:-1,tile=3x3', '-frames:v', '1', str(Path(IN).parent / '장' / '짧은판.jpg')], check=True)
