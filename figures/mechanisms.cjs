/* Convert native SVG via Chromium. npm install playwright && npx playwright install chromium
   Optional BROWSER_PATH points to a compatible installed Chrome or Edge binary. */
const fs = require('node:fs'), path = require('node:path'), zlib = require('node:zlib');
const {chromium} = require('playwright');
function withDpi(buf, dpi) {
  const chunk = Buffer.alloc(21); chunk.writeUInt32BE(9,0); chunk.write('pHYs',4);
  [8,12].forEach(i=>chunk.writeUInt32BE(Math.round(dpi/0.0254),i)); chunk[16]=1;
  let c=0xffffffff;
  for(const b of chunk.subarray(4,17)) { c^=b;for(let n=8;n;n--) c=((c>>>1) ^ ((c&1)?0xedb88320:0)); }
  chunk.writeUInt32BE((c^0xffffffff)>>>0,17);
  const parts=[buf.subarray(0,33),chunk];
  for(let pos=33;pos<buf.length;) {
    const len=buf.readUInt32BE(pos)+12;
    if(buf.toString('ascii',pos+4,pos+8)!=='pHYs') parts.push(buf.subarray(pos,pos+len));
    pos+=len;
  }
  return Buffer.concat(parts)
}
(async()=>{
  const options={headless:true};
  if(process.env.BROWSER_PATH)options.executablePath=process.env.BROWSER_PATH;
  const browser=await chromium.launch(options);
  try{
    for (const file of fs.readdirSync(__dirname).filter(s=>/^fig[123]_.*\.svg$/.test(s))) {
      const base=path.join(__dirname,file.slice(0,-4)),svg=fs.readFileSync(base+'.svg','utf8');
      const [w,h]=/viewBox="0 0 (\d+) (\d+)"/.exec(svg).slice(1).map(Number);
      const page=await browser.newPage({viewport:{width:w,height:h},deviceScaleFactor:2.5});
      const mm=146.3;
      await page.setContent('<style>*{margin:0;padding:0}svg{display:block}@page{size:'+mm+'mm '+(h/w*mm)+'mm;margin:0}@media print{svg{width:100%;height:auto}body{overflow:hidden}}</style>'+svg);
      await page.evaluate(()=>document.fonts.ready);
      const problems=await page.evaluate(()=>{
        const texts=[...document.querySelectorAll('text')].map(t=>({box:t.getBBox(),t:t.textContent}));
        const issues=[];
        texts.forEach(({box:b,t},i)=>{
          if(b.x<0||b.y<0||b.x+b.width>innerWidth||b.y+b.height>innerHeight)issues.push('overflow '+t);
          for(const {box:q,t:u} of texts.slice(i+1)) if(Math.min(b.x+b.width,q.x+q.width)-Math.max(b.x,q.x)>1 && Math.min(b.y+b.height,q.y+q.height)-Math.max(b.y,q.y)>3) issues.push([t,u]);
        });return issues
      });
      console.log(file,problems);
      const buf=await page.screenshot({type:'png'});
      fs.writeFileSync(base+'.png',withDpi(buf,w*2.5*25.4/mm));
      await page.pdf({path:base+'.pdf',preferCSSPageSize:true,printBackground:true,tagged:true});
      await page.close();
    }
  } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});

