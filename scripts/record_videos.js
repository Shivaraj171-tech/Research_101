// Records one MP4 explainer per paper from explainers/index.html (video mode).
// Usage: node scripts/record_videos.js <outdir> <slug> [<slug> ...]
// Each scene: 2.5 s of entry animation captured at 10 fps, then the final frame held for the
// rest of the scene's reading time. Frames are joined with ffmpeg (H.264, yuv420p).
const {chromium}=require('playwright'); const fs=require('fs'), path=require('path'), {execFileSync}=require('child_process');
const ROOT=path.resolve(__dirname,'..'); const [out,...slugs]=process.argv.slice(2);
(async()=>{ const b=await chromium.launch();
  for(const slug of slugs){ const tmp=fs.mkdtempSync('/tmp/frames-'+slug+'-'); const p=await b.newPage({viewport:{width:1280,height:720}});
    await p.goto('file://'+ROOT+'/explainers/index.html?video=1&frames=1&p='+slug); await p.waitForTimeout(300);
    const n=await p.evaluate(()=>window.__n), dw=await p.evaluate(()=>window.__dwell); let list='', k=0;
    for(let i=0;i<n;i++){ await p.evaluate(i=>window.__scene(i),i);
      for(let f=0;f<25;f++){ const fn=path.join(tmp,`f${String(k++).padStart(5,'0')}.png`); await p.screenshot({path:fn}); list+=`file '${fn}'\nduration ${f<24?0.1:Math.max(1,dw[i]/1000-2.4).toFixed(2)}\n`; await p.waitForTimeout(70); } }
    list+=`file '${path.join(tmp,`f${String(k-1).padStart(5,'0')}.png`)}'\n`; fs.writeFileSync(path.join(tmp,'list.txt'),list); await p.close();
    execFileSync('ffmpeg',['-y','-loglevel','error','-f','concat','-safe','0','-i',path.join(tmp,'list.txt'),'-vf','fps=10,format=yuv420p','-c:v','libx264','-preset','medium','-crf','26','-tune','stillimage','-movflags','+faststart',path.join(out,slug+'.mp4')]);
    fs.rmSync(tmp,{recursive:true,force:true}); console.log('done',slug); }
  await b.close(); })();
