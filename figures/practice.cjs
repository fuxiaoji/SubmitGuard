/* Four cropped viewports on unaltered local execution screenshots. */
const {chromium}=require('../frontend/node_modules/playwright')
const fs=require('fs'),path=require('path')
const sources=['01-input','02-evidence','03-tools','04-delivery']
const imgs=sources.map(n=>fs.readFileSync(path.join(__dirname,'..','screenshots',n+'.png')).toString('base64'))
let svg='<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 1760 1040"><rect width="1760" height="1040" fill="white"/>'
function panel(x,y,label){
 svg+='<rect x="'+x+'" y="'+y+'" width="848" height="485" rx="16" fill="#f5f8fc" stroke="#cbd9e6" stroke-width="2"/><text x="'+(x+22)+'" y="'+(y+37)+'" font-family="Microsoft YaHei, sans-serif" font-size="23" font-weight="bold" fill="#243246">'+label+'</text>'
}
function view(i,x,y,w,h,clip){
 svg+='<svg x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" viewBox="'+clip+'" preserveAspectRatio="xMidYMin meet"><image width="1440" height="900" xlink:href="data:image/png;base64,'+imgs[i]+'"/></svg>'
}
panel(20,15,'(a)  选择稿件和投稿阶段');view(0,31,67,826,423,'248 180 830 454')
panel(892,15,'(b)  核对官方原文与署名证据');view(1,903,75,826,409,'248 361 830 410')
panel(20,528,'(c)  比较源码与编译日志');view(2,34,598,492,391,'265 432 480 364');view(2,535,588,317,398,'1122 299 313 407')
panel(892,528,'(d)  下载复核包和单项文件');view(3,903,594,826,407,'248 357 830 407')
svg+='</svg>'
const base=path.join(__dirname,'fig4_practice')
fs.writeFileSync(base+'.svg',svg)
;(async()=>{
 const browser=await chromium.launch({channel:process.env.SG_BROWSER||'msedge'})
 const page=await browser.newPage({viewport:{width:1760,height:1040},deviceScaleFactor:1.75})
 await page.setContent('<style>*{margin:0}svg{display:block}@page{size:1760px 1040px;margin:0}</style>'+svg)
 await page.evaluate(()=>document.fonts.ready)
 await page.screenshot({path:base+'.png'})
 await page.pdf({path:base+'.pdf',preferCSSPageSize:true,printBackground:true})
 await browser.close()
})()

