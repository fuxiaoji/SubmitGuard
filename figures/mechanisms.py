"""Editable sources for the three diagrams. Python 3.10+ and stdlib create SVG.
Run 'node mechanisms.cjs' with Playwright and Chromium for PDF and PNG.
All rule examples are independent illustrations, not test performance claims.
"""
from pathlib import Path
from xml.sax.saxutils import escape
from math import cos,sin,radians
import json
ROOT=Path(__file__).resolve().parent
W=1160
INK='#243246'; SUB='#44596F'; LINE='#72859A'; WHITE='#FFFFFF'
BLUE='#DCE6F1'; PURPLE='#E7E1F3'; TEAL='#DCEDEB'; ORANGE='#F3E5D2'; GREEN='#DDEBDD'
B='#355C85'; P='#634887'; T='#17665F'; O='#90521F'; G='#276143'; RED='#9A3D43'
FONT="Arial, 'Microsoft YaHei', 'Noto Sans CJK SC', 'Noto Sans SC', sans-serif"
MONO="Consolas, 'DejaVu Sans Mono', monospace"
out=[]
def start(height,title,desc):
 global H
 H=height
 out.clear()
 out.append(f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">
<title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc>
<defs>""")
 for i,c in enumerate([LINE,B,P,T,O,G,RED,INK]):
  out.append(f'<marker id="m{i}" markerWidth="9" markerHeight="9" refX="7.2" refY="4.5" orient="auto" markerUnits="userSpaceOnUse"><path d="M0 0 L8 4.5 L0 9Z" fill="{c}"/></marker>')
 out.append('</defs>');rect(0,0,W,H,WHITE,0)
def save(name):
 (ROOT/(name+'.svg')).write_text('\n'.join(out+['</svg>']),encoding='utf-8')
def rect(x,y,w,h,fill=WHITE,r=10,stroke='none',sw=1.6,dash=''):
 out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-dasharray="{dash or "none"}"/>')
def text(x,y,s,size=22,c=INK,bold=False,a='middle',mono=False):
 out.append(f'<text x="{x}" y="{y}" text-anchor="{a}" fill="{c}" font-family="{MONO if mono else FONT}" font-size="{size}" font-weight="{700 if bold else 400}">{escape(str(s))}</text>')
def path(d,c=LINE,sw=2,arrow=False,dash='',fill='none'):
 mk=f' marker-end="url(#m{[LINE,B,P,T,O,G,RED,INK].index(c)})"' if arrow else ''
 out.append(f'<path d="{d}" fill="{fill}" stroke="{c}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="{dash or "none"}"{mk}/>')
def line(x,y,X,Y,c=LINE,sw=2,arrow=True,dash=''):
 path(f'M{x} {y} L{X} {Y}',c,sw,arrow,dash)
def circle(x,y,r,fill=WHITE,c=LINE,sw=2):
 out.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{c}" stroke-width="{sw}"/>')
def tag(x,y,w,h,s,fill,c=INK,fs=22,stroke='none',r=9,dash=''):
 rect(x,y,w,h,fill,r,stroke,1.7,dash);text(x+w/2,y+h/2+fs*.35,s,fs,c,True)
def doc(x,y,col,bg,title):
 path(f'M{x} {y} h39 l15 15 v53 h-54Z',col,2.4,fill=WHITE)
 path(f'M{x+39} {y} v15 h15',col,2.4)
 line(x+10,y+22,x+31,y+22,col,2,False);line(x+10,y+29,x+42,y+29,col,2,False)
 tag(x-6,y+36,65,25,title,bg,col,17,'none',4)
def folder(x,y,col,bg):
 path(f'M{x} {y} h16 l7 7 h32 v30 h-55Z',col,2.1,fill=WHITE)
 path(f'M{x} {y+13} h58 l-4 25 h-54Z',col,2.1,fill=bg)
def pane(x,w,s,en,bg,c):
 rect(x,2,w,H-4,'#FBFCFE',14,'#C6D1DE',1.6)
 rect(x+1,3,w-2,79,bg,13);rect(x+1,59,w-2,23,bg,0)
 text(x+w/2,35,s,25,c,True);text(x+w/2,64,en,19,c,True)
def window(x,y,w,h):
 rect(x,y,w,h,WHITE,9,'#9EB3CA',2);rect(x+1,y+1,w-2,24,BLUE,8);rect(x+1,y+12,w-2,14,BLUE,0)
 for i in range(3):circle(x+13+i*13,y+13,3.1,B,'none',0)
def fig1():
 start(568,"Figure 1. Overview of SubmitGuard's Rule-to-Action Framework","跨指南示意。先取得论文及官方指南，生成带有出处的规则，再分别查找文件证据，执行并复核安全操作。无法核实的项目由作者确认。")
 for args in [(2,201,'(a) 获取材料','Acquire',BLUE,B),(216,237,'(b) 编译规则','Compile · DRC',PURPLE,P),(466,398,'(c) 关联证据与操作','Ground & Act · ELAG',TEAL,T),(877,281,'(d) 执行与复核','Verify & Deliver · EVR',ORANGE,O)]:pane(*args)
 for x in [201,451,862]:
  circle(x+8,43,12,WHITE,'#ABBAC9',1.3);line(x+1,43,x+15,43,INK,2.3)
 doc(37,116,B,BLUE,'PDF');doc(116,116,B,BLUE,'TeX')
 text(102,221,'论文与源文件',23,INK,True)
 line(27,243,178,243,'#BACADA',1.5,False)
 text(102,281,'选择投稿目标',22,B,True)
 line(102,294,102,320,B)
 window(16,332,172,157)
 text(102,391,'官方指南',23,B,True)
 text(102,429,'“Not exceed',20,SUB);text(102,455,'300 words”',20,SUB)
 text(102,531,'PLOS ONE',21,B,True)
 tag(231,104,207,51,'指南文本提取',PURPLE,P,23)
 text(334,185,'匹配条款与参数',21,SUB)
 line(334,198,334,221,P)
 for i,(lab,detail) in enumerate([('R1   匿名','检查作者字段'),('R2   摘要','最多 300 词'),('R3   投稿信','单独文件')]):
  x=230+i*8;y=232+i*78
  rect(x,y,192,72,WHITE,8,'#B8A9D3',1.7)
  text(x+14,y+29,lab,22,P,True,'start');text(x+14,y+57,detail,20,SUB,False,'start')
 text(334,505,'附阶段、原句与来源',20,P,True);text(334,533,'模型辅助排序',20,P,True)
 for x,s in [(504,'规则'),(611,'文件证据'),(770,'工具与结果')]:text(x,128,s,21,T,True)
 for i,(a,b,c,d) in enumerate([('main.tex','作者字段','匿名检查','定位署名'),('摘要段落','英文词项','统计词数','对照上限'),('文件目录','附件列表','查找投稿信','缺失则标记')]):
  y=155+i*104
  circle(505,y+41,23,TEAL,T);text(505,y+48,f'R{i+1}',20,T,True)
  line(531,y+41,545,y+41,T,1.8)
  rect(549,y,122,82,WHITE,9,'#A8C8C3',1.6)
  text(610,y+33,a,21,INK,True);text(610,y+62,b,20,SUB)
  line(675,y+41,694,y+41,T,1.8)
  rect(698,y,148,82,TEAL,9)
  text(772,y+33,c,21,T,True);text(772,y+62,d,20,INK)
 line(493,475,837,475,'#BED3D0',1.6,False)
 text(665,506,'按规则保存证据和处理结果',21,T,True)
 text(665,536,'示例取自不同投稿指南',19,SUB)
 for y,label,fill,c in [(105,'制订修复计划',ORANGE,O),(200,'修改工程副本',ORANGE,O),(295,'编译与复检',GREEN,G)]:
  tag(896,y,190,55,label,fill,c,23)
 line(991,161,991,195,O);line(991,256,991,290,O)
 path('M1087 322 H1137 V133 H1090',O,2.5,True,'7 5')
 rect(1100,169,46,119,'#FBFCFE',3)
 for i,s in enumerate('失败重试'):text(1123,196+i*25,s,20,O,True)
 line(991,352,991,387,G)
 rect(895,394,245,152,GREEN,11)
 folder(911,414,G,GREEN);text(1049,445,'文件交付',24,G,True)
 text(1017,489,'源码与核验报告',21,INK);text(1017,521,'列出待确认事项',21,INK)
 save('fig1_rule_to_action')
def fig2():
 start(546,"Figure 2. Evidence-Guided Cross-Venue Migration","NeurIPS 2025 与 ICLR 2026 的初投示例。更换样式包，保留 article 文档类。差分中的移除表示退出本次规则集，不指示删除任何文件。")
 pane(2,263,'(a) 原投稿工程','Source venue',BLUE,B)
 pane(279,597,'(b) 规则差分与依赖','VenueDiff',TEAL,T)
 pane(890,268,'(c) 目标工程','Target venue',GREEN,G)
 text(133,125,'NeurIPS 2025',26,B,True)
 text(1024,125,'ICLR 2026',26,G,True)
 for x,col,bg,sty,l1,l2 in [(2,B,BLUE,'neurips_2025','原论文与附件','保留原始文件'),(892,G,GREEN,'iclr2026_conference','目标样式与源码','检查报告与差异')]:
  doc(x+43,152,col,bg,'TeX');doc(x+153,152,col,bg,'PDF')
  text(x+132,258,l1,22,INK,True)
  rect(x+13,284,237,110,WHITE,9,'#BDCAD7')
  text(x+132,316,'文档类  article',22,col,True)
  text(x+132,348,'样式包',20,SUB)
  text(x+132,378,sty,19,INK,False,'middle',True)
  folder(x+104,428,col,bg)
  text(x+132,509,l2,22,col,True)
 for x,s in [(374,'规则变化'),(548,'原要求 → 目标要求'),(760,'核对范围')]:text(x,124,s,21,T,True)
 for i,(op,src,dep,bg,c) in enumerate([('保留  Keep','匿名 → 匿名','作者字段',BLUE,B),('修改  Modify','原样式 → 新样式','main.tex',ORANGE,O),('移出  Remove','原会议清单 → 移出','原文件保留','#F5E4E5',RED),('新增  Add','建议说明可复现性','正文',GREEN,G),('待定  Unknown','来源或条件不明','人工确认',WHITE,SUB)]):
  y=144+i*52
  tag(294,y,161,42,op,bg,c,18.5,c if i==4 else 'none',7,'5 4' if i==4 else '')
  text(569,y+28,src,20,INK)
  line(674,y+20,708,y+20,LINE,1.9)
  text(783,y+28,dep,20,SUB,True)
 line(302,408,853,408,'#ACC6C2',1.7,False)
 text(577,436,'迁移计划',21,T,True)
 for i,(lab,fill,c) in enumerate([('比较规则',BLUE,B),('切换样式',PURPLE,P),('重新编译',ORANGE,O),('检查差异',GREEN,G)]):
  x=294+i*147;tag(x,450,126,43,lab,fill,c,21)
  if i<3:line(x+128,471,x+143,471,LINE,2)
 text(577,528,'保留科研内容   Preserve Scientific Content',20,T,True)
 save('fig2_venue_diff')
def fig3():
 data=json.loads((ROOT/'fig3_evidence.json').read_text(encoding='utf-8'))
 assert 'Undefined control sequence' in data['error'] and 'amsmath.sty' in data['package_line'] and '(1 page,' in data['result']
 start(564,'Figure 3. Execute–Verify–Repair Loop','ICLR 样例的受限编译过程。第 1 轮报错，补入 amsmath 后第 2 轮生成一页 PDF。')
 rect(2,2,575,560,'#FAFCFE',14,'#BACBD9',1.7)
 rect(594,2,564,560,WHITE,14,'#BACBD9',1.7)
 text(27,45,'(a) 任务状态与反馈',26,INK,True,'start')
 text(619,45,'(b) ICLR 2026 编译记录',26,INK,True,'start')
 line(26,66,552,66,'#BACBD9',1.6,False);line(617,66,1136,66,'#BACBD9',1.6,False)
 # Curves follow the observed iteration order; success leaves the cycle at Verify.
 path('M372 122 Q467 121 477 189',O,3,True)
 path('M477 267 Q474 329 425 355',T,3,True)
 line(321,396,252,396,G,3)
 path('M143 355 Q91 323 94 268',O,3,True,'7 5')
 path('M94 187 Q97 121 202 122',P,3,True,'7 5')
 for x,y,lbl,detail,bg,col in [(205,87,'1   Plan','确定修复范围',BLUE,B),(391,192,'2   Execute','运行编译器',ORANGE,O),(323,359,'3   Observe','读取日志',TEAL,T),(77,359,'4   Verify','核对输出',GREEN,G),(12,192,'5   Repair','补入宏包',PURPLE,P)]:
  rect(x,y,170,73,bg,11)
  text(x+85,y+29,lbl,21,col,True);text(x+85,y+57,detail,20,INK)
 circle(286,258,83,WHITE,'#ACC0D1',2.2)
 text(286,234,'当前任务',22,INK,True)
 text(286,267,'main.tex',21,B,True,'middle',True)
 text(286,298,'工作副本',20,SUB)
 line(162,434,162,478,G,2.7)
 tag(47,483,230,53,'成功后交付文件',GREEN,G,22)
 text(416,493,'虚线表示失败后',20,O,True)
 text(416,523,'调整计划并重试',20,O,True)
 for x,y,c in [(628,114,RED),(628,269,P),(628,411,G)]:circle(x,y,7,c,'none',0)
 line(628,132,628,248,LINE,2);line(628,286,628,392,LINE,2)
 text(649,122,'第 1 轮    未生成 PDF',23,RED,True,'start')
 rect(648,142,489,95,'#FBF0F0',8)
 text(663,179,data['error'],18.5,RED,False,'start',True)
 text(663,211,data['context'].replace('  ',' '),19,RED,False,'start',True)
 text(649,277,'定位命令    只修改导言区',23,P,True,'start')
 rect(648,297,489,74,'#F1EDF8',8)
 text(664,343,r'+ \usepackage{amsmath}',23,P,True,'start',True)
 text(649,419,'第 2 轮    成功生成 1 页 PDF',23,G,True,'start')
 rect(648,439,489,98,'#EDF5EF',8)
 result=data['result'].split(' (',1)
 text(664,477,result[0],20,G,False,'start',True)
 text(664,511,'('+result[1],20,G,False,'start',True)
 save('fig3_evr')
if __name__=='__main__':
 fig1();fig2();fig3()

