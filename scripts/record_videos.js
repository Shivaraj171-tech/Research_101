// Records one MP4 explainer per paper from explainers/index.html (video mode).
// Usage: node scripts/record_videos.js [--short] <outdir> <slug> [<slug> ...]
//   --short  60-90 s version: goal, one method step, results, first math step, main flaw, takeaway.
// Each scene: its animation (math revealed line by line, live figures sweeping) is captured
// at about 10 fps with real timestamps, then the last frame is held for the rest of the scene's
// reading time. Writes <slug>.mp4 (H.264 + soft subtitles + chapters) and <slug>.srt.
const {chromium}=require('playwright'); const fs=require('fs'), path=require('path'), {execFileSync}=require('child_process');
const ROOT=path.resolve(__dirname,'..'); let args=process.argv.slice(2); const SHORT=args[0]==='--short'; if(SHORT) args=args.slice(1);
const [out,...slugs]=args; fs.mkdirSync(out,{recursive:true});
const ts=s=>{const ms=Math.round(s*1000),h=Math.floor(ms/3.6e6),m=Math.floor(ms%3.6e6/6e4),se=Math.floor(ms%6e4/1000);return `${String(h).padStart(2,'0')}:${String(m).padStart(2,'0')}:${String(se).padStart(2,'0')},${String(ms%1000).padStart(3,'0')}`;};
const esc=t=>t.replace(/[=;#\\\n]/g,m=>'\\'+m);
(async()=>{ const b=await chromium.launch();
  for(const slug of slugs){ const tmp=fs.mkdtempSync('/tmp/frames-'+slug+'-'); const p=await b.newPage({viewport:{width:1280,height:720}});
    await p.goto('file://'+ROOT+'/explainers/index.html?video=1&frames=1'+(SHORT?'&short=1':'')+'&p='+slug); await p.waitForTimeout(300);
    const info=await p.evaluate(()=>({n:window.__n,dw:window.__dwell,an:window.__anim,ch:window.__chap,subs:window.__subs,title:window.__title}));
    let list='', k=0, t=0; const starts=[];
    for(let i=0;i<info.n;i++){ starts.push(t); await p.evaluate(i=>window.__scene(i),i); const t0=Date.now(), total=info.dw[i]/1000, anim=Math.min(info.an[i],total-1);
      let last=null, lastT=0;
      while(true){ const el=(Date.now()-t0)/1000; const fn=path.join(tmp,`f${String(k++).padStart(5,'0')}.png`); await p.screenshot({path:fn});
        const now=(Date.now()-t0)/1000; if(last){ list+=`file '${last}'\nduration ${(now-lastT).toFixed(3)}\n`; } last=fn; lastT=now;
        if(el>=anim) break; await p.waitForTimeout(40); }
      const hold=Math.max(.5,total-lastT); list+=`file '${last}'\nduration ${hold.toFixed(3)}\n`; t+=lastT+hold; }
    list+=`file '${path.join(tmp,`f${String(k-1).padStart(5,'0')}.png`)}'\n`; fs.writeFileSync(path.join(tmp,'list.txt'),list); await p.close();
    // subtitles: each scene's sentences share its time in proportion to their length
    let srt='', c=1; for(let i=0;i<info.n;i++){ const a=starts[i], e=i+1<info.n?starts[i+1]:t; const ss=info.subs[i], L=ss.reduce((x,y)=>x+y.length,0)||1; let u=a;
      for(const s of ss){ const d=(e-a)*s.length/L; srt+=`${c++}\n${ts(u)} --> ${ts(u+d-0.05)}\n${s}\n\n`; u+=d; } }
    fs.writeFileSync(path.join(out,slug+'.srt'),srt);
    // chapters: merge consecutive scenes with the same chapter name
    let meta=`;FFMETADATA1\ntitle=${esc(info.title)}\n`; for(let i=0;i<info.n;i++){ if(i>0&&info.ch[i]===info.ch[i-1]) continue; let j=i; while(j+1<info.n&&info.ch[j+1]===info.ch[i]) j++;
      meta+=`\n[CHAPTER]\nTIMEBASE=1/1000\nSTART=${Math.round(starts[i]*1000)}\nEND=${Math.round((j+1<info.n?starts[j+1]:t)*1000)}\ntitle=${esc(info.ch[i])}\n`; }
    fs.writeFileSync(path.join(tmp,'meta.txt'),meta);
    execFileSync('ffmpeg',['-y','-loglevel','error','-f','concat','-safe','0','-i',path.join(tmp,'list.txt'),'-i',path.join(out,slug+'.srt'),'-i',path.join(tmp,'meta.txt'),
      '-map','0:v','-map','1:s','-map_metadata','2','-map_chapters','2','-vf','fps=10,format=yuv420p','-c:v','libx264','-preset','medium','-crf','26','-tune','stillimage',
      '-c:s','mov_text','-metadata:s:s:0','language=eng','-movflags','+faststart',path.join(out,slug+'.mp4')]);
    fs.rmSync(tmp,{recursive:true,force:true}); console.log('done',slug,t.toFixed(0)+'s'); }
  await b.close(); })();
