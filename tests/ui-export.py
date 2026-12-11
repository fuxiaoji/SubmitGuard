"""Burn the real-time recorder's labels into a silent 16:9 MP4. No generated product states."""
import json, tempfile, subprocess, os, sys, re
from pathlib import Path
import imageio_ffmpeg

ROOT=Path(__file__).resolve().parent.parent
SOURCE=Path(os.environ.get('SG_RECORD_DIR',Path(tempfile.gettempdir())/'submitguard-capture'))
TARGET=ROOT/'demo'
TARGET.mkdir(exist_ok=True)
FFMPEG=imageio_ffmpeg.get_ffmpeg_exe()
take=json.loads((SOURCE/'take.json').read_text(encoding='utf-8'))
events=take['captions']
start=max(events[0]['time']+.18, .35)
end=take['end']
duration=end-start
assert 120 <= duration <= 240, f'Review or trim the raw take, {duration:.1f} s'
def tc(t):
    a=round(max(t,0)*100)
    return f'{a//360000}:{a//6000%60:02}:{a//100%60:02}.{a%100:02}'
def mmss(t):
    return f'{int(t)//60:02}:{int(t)%60:02}'
def run(*args):
    return subprocess.run([FFMPEG,'-hide_banner','-loglevel','error','-nostdin','-y',*map(str,args)],cwd=SOURCE,check=True)
ass = r"""[Script Info]
ScriptType: v4.00+
PlayResX: 1600
PlayResY: 900
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Section,Microsoft YaHei,28,&H00FFC795,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,4,0,0,0,1
Style: Caption,Microsoft YaHei,30,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,4,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
script=[
    '# SubmitGuard 产品实录',
    '',
    '本片为静音操作实录，画面来自 Edge 内的本地工作台和公开网页。底部字幕按点击与任务返回的实际时间加入，光标标记跟随录制时的鼠标事件。示例署名及库存数据均为软件测试构造，未使用私人论文。',
    '',
    '## 分镜与字幕',
    '',
    '| 起止时间 | 章节 | 解说 |',
    '|---|---|---|',
]
for i,e in enumerate(events):
    a=max(0,e['time']-start)
    b=(events[i+1]['time'] if i+1<len(events) else end)-start
    for field,style,x in [('chapter','Section',44),('body','Caption',254)]:
        s=e[field].replace('{','（').replace('}','）').replace('\n',' ')
        ass += 'Dialogue: 0,'+tc(a)+','+tc(b)+','+style+',,0,0,0,,{'+chr(92)+'pos('+str(x)+',860)}'+s+'\n'
    script.append(f"| {mmss(a)}–{mmss(b)} | {e['chapter']} | {e['body']} |")
script+=['','## 本次执行记录','']
for t in take['tasks']:
    engine=t.get('model') or t['provider']
    script.append(f"- {t['mode']} / {t['venue']} / {engine}。{t['summary']}")
script+=['','## 复现方法','','1. 启动本地完整版、隔离编译环境与 Ollama。确认能访问目标会议指南。','2. 在项目根目录运行 `node tests/ui-record.cjs`，仅使用公开示例。','3. 安装 imageio-ffmpeg 和中文字体后运行 `python tests/ui-export.py`。原录屏和时间标记默认写入系统临时目录下的 submitguard-capture。','4. 每次重录都需复核字幕和运行结果。官网、模型及网络状态变化可能改变画面和时长。','']
(SOURCE/'captions.ass').write_text(ass,encoding='utf-8-sig')
vf='pad=1600:900:0:0:color=0x112441,drawbox=x=0:y=820:w=iw:h=3:color=0x3162E4:t=fill,drawbox=x=220:y=841:w=2:h=38:color=0x536C91:t=fill,ass=captions.ass'
dest=TARGET/'SubmitGuard_Demo.mp4'
args=['-ss',f'{start:.3f}','-i','take.webm','-t',f'{duration:.3f}','-vf',vf,'-an','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-threads','5','-movflags','+faststart']
run(*args,dest)
run('-ss','2','-i',dest,'-frames:v','1',TARGET/'demo_thumbnail.png')
(TARGET/'demo_script.md').write_text('\n'.join(script),encoding='utf-8')
(TARGET/'capture_events.json').write_text(json.dumps(take['tasks'],ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(f'{duration:.1f} s, {dest.stat().st_size/1e6:.2f} MB')

