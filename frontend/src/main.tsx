import React,{useState} from 'react';import {createRoot} from 'react-dom/client';
type Layer={id:string,name:string,visible:boolean};
function App(){
 const[frames,setFrames]=useState<any[]>([]);const[sel,setSel]=useState('');const[headline,setHeadline]=useState('BURNING CASH');
 const[color,setColor]=useState('#ffffff');const[size,setSize]=useState(110);const[x,setX]=useState(64);const[y,setY]=useState(520);
 const[layers,setLayers]=useState<Layer[]>([{id:'bg',name:'Background frame',visible:true},{id:'head',name:'Headline',visible:true},{id:'logo',name:'Logo',visible:true}]);
 const[active,setActive]=useState('head');const[out,setOut]=useState('');const[drag,setDrag]=useState('');const[hist,setHist]=useState<string[]>([]);const[hi,setHi]=useState(-1);
 async function upload(e:any){const fd=new FormData();fd.append('video',e.target.files[0]);const d=await(await fetch('/video/frames',{method:'POST',body:fd})).json();setFrames(d.frames||[]);if(d.frames?.[0])setSel(d.frames[0].file);}
 async function exportImg(fmt:string){const r=await fetch(`/compose/layers?frame=${sel}&fmt=${fmt}`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({headline,text_color:color,font_size:size,x,y,show_headline:layers.find(l=>l.id==='head')?.visible,show_background:layers.find(l=>l.id==='bg')?.visible})});const d=await r.json();setOut(d.file);}
 function move(id:string){if(!drag||drag===id)return;const a=[...layers];const i=a.findIndex(l=>l.id===drag),j=a.findIndex(l=>l.id===id);const[m]=a.splice(i,1);a.splice(j,0,m);setLayers(a);}
 return <div style={{background:'#0e0f11',color:'#eee',minHeight:'100vh',fontFamily:'system-ui'}}>
 <header style={{display:'flex',gap:12,padding:16,borderBottom:'1px solid #26282c',alignItems:'center'}}><b>THUMBCRAFT AI</b><span style={{color:'#888',fontSize:13}}>1 Upload video → 2 Pick frame → 3 Edit → 4 Export 1280×720</span>
 <input type="file" accept="video/*" onChange={upload}/>
 <button onClick={()=>{if(hi>0){setHi(hi-1);setHeadline(hist[hi-1])}}}>Undo</button><button onClick={()=>{if(hi<hist.length-1){setHi(hi+1);setHeadline(hist[hi+1])}}}>Redo</button><button onClick={()=>{const h=[...hist.slice(0,hi+1),headline];setHist(h);setHi(h.length-1)}}>Save</button><button onClick={()=>exportImg('jpg')}>Export JPG</button><button onClick={()=>exportImg('png')}>Export PNG</button></header>
 <div style={{display:'flex'}}>
  <aside style={{width:220,padding:16,borderRight:'1px solid #26282c'}}><h3>Layers</h3>
  {layers.map(l=><div key={l.id} draggable onDragStart={()=>setDrag(l.id)} onDragOver={e=>e.preventDefault()} onDrop={()=>move(l.id)} onClick={()=>setActive(l.id)} style={{padding:10,marginBottom:6,borderRadius:8,cursor:'grab',background:active===l.id?'#1c1e22':'transparent'}}>
  {l.name} <button onClick={e=>{e.stopPropagation();setLayers(layers.map(v=>v.id===l.id?{...v,visible:!v.visible}:v))}}>{l.visible?'👁':'—'}</button></div>)}
  <h3>Frames</h3>{frames.map(f=><img key={f.file} src={`/files/${f.file}`} onClick={()=>setSel(f.file)} style={{width:'100%',marginBottom:8,border:sel===f.file?'3px solid #c8a96a':'1px solid #333',cursor:'pointer'}}/>)}
  </aside>
  <main style={{flex:1,padding:24}}><div style={{position:'relative',width:960,height:540,background:'#000'}}>
  {sel&&layers[0].visible&&<img src={`/files/${sel}`} style={{width:'100%',height:'100%',objectFit:'cover'}}/>}
  {layers.find(l=>l.id==='head')?.visible&&<div draggable onDragEnd={e=>{setX(Math.max(0,e.clientX-300));setY(Math.max(0,e.clientY-150));}} style={{position:'absolute',left:x*0.75,top:y*0.75,fontSize:size*0.75,fontWeight:800,color,textShadow:'3px 3px 0 #000',cursor:'move'}}>{headline}</div>}
  </div>{out&&<img src={`/files/${out}`} style={{width:640,marginTop:20}}/>}</main>
  <aside style={{width:260,padding:16,borderLeft:'1px solid #26282c'}}><h3>Properties</h3>
  <label>Headline<input value={headline} onChange={e=>setHeadline(e.target.value)} style={{width:'100%',padding:8,margin:'6px 0 14px'}}/></label>
  <label>Colour<input type="color" value={color} onChange={e=>setColor(e.target.value)} style={{width:'100%',margin:'6px 0 14px'}}/></label>
  <label>Font size {size}<input type="range" min={40} max={180} value={size} onChange={e=>setSize(+e.target.value)} style={{width:'100%'}}/></label>
  <label>X {x}<input type="range" min={0} max={900} value={x} onChange={e=>setX(+e.target.value)} style={{width:'100%'}}/></label>
  <label>Y {y}<input type="range" min={0} max={620} value={y} onChange={e=>setY(+e.target.value)} style={{width:'100%'}}/></label>
  </aside>
 </div></div>}
createRoot(document.getElementById('root')!).render(<App/>);
