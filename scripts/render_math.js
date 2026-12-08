// Reads a JSON list of TeX strings on stdin, prints a JSON list of KaTeX HTML (display mode).
// KaTeX is looked up in KATEX_DIR (default ../tools/node_modules/katex next to the repo).
const path=require('path'); const dir=process.env.KATEX_DIR||path.resolve(__dirname,'../../tools/node_modules/katex');
const katex=require(dir); let inp=''; process.stdin.on('data',d=>inp+=d).on('end',()=>{
  const out=JSON.parse(inp).map(t=>katex.renderToString(t,{displayMode:true,throwOnError:true,output:'html'})); process.stdout.write(JSON.stringify(out)); });
