// Analytic ray tracing of a finite triangular glass prism. No external renderer.
(() => {
  const host = document.querySelector(".optics"),
    hero = document.querySelector(".hero"),
    canvas = document.querySelector("#glass");
  const motion = matchMedia("(prefers-reduced-motion: reduce)"),
    small = matchMedia("(max-width: 960px)");
  if (
    !host ||
    small.matches ||
    motion.matches ||
    navigator.connection?.saveData ||
    navigator.deviceMemory <= 2 ||
    navigator.hardwareConcurrency <= 2
  )
    return;
  const gl = canvas.getContext("webgl2", {
    antialias: false,
    alpha: false,
    powerPreference: "low-power",
  });
  if (!gl) return;
  const vertex = `#version 300 es
out vec2 uv;
void main(){
 vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
 uv=p; gl_Position=vec4(p*2.-1.,0.,1.);
}`;
  const frag = `#version 300 es
precision highp float;
in vec2 uv;
out vec4 pixel;
uniform float t, travel;
uniform vec2 look;
const vec3 sea=vec3(.02,.92,.72), ice=vec3(.66,1.,.94);
const vec4 planes[5]=vec4[5](vec4(.866025,.5,0.,.505),vec4(-.866025,.5,0.,.505),vec4(0.,-1.,0.,.59),vec4(0.,0.,1.,.34),vec4(0.,0.,-1.,.34));
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}
vec3 local(vec3 v){v.xy=rot(-.16-.14*sin(t*.57)-travel*.41)*v.xy;v.xz=rot(.56+look.x*.54+.36*sin(t*.68)+travel*2.48)*v.xz;v.yz=rot(.21+look.y*.32+.15*cos(t*.61)+.34*sin(travel*5.))*v.yz;return v;}
bool hit(vec3 o,vec3 d,out float a,out float b,out vec3 na,out vec3 nb){
 a=-100.;b=100.;na=vec3(0.);nb=na;
 for(int i=0;i<5;i++){
  vec3 n=planes[i].xyz;float v=dot(d,n);
  float h=(planes[i].w-dot(o,n))/(abs(v)<.00001?.00001:v);
  if(v<0.&&h>a){a=h;na=n;}
  if(v>=0.&&h<b){b=h;nb=n;}
 }
 return a<b&&b>0.;
}
float rim(vec3 p,vec3 n){
 float edge=10.;
 for(int i=0;i<5;i++)if(dot(n,planes[i].xyz)<.999)edge=min(edge,abs(dot(p,planes[i].xyz)-planes[i].w));
 return edge;
}
float glow(float d,float k){return exp(-abs(d)*k);}
vec3 studio(vec3 d){
 float h=d.y+.34*d.x;
 return vec3(.001,.007,.010)+sea*(.23*glow(h-.21,20.)+.32*glow(h+.42,32.)+.14*glow(d.x-.54,23.))+ice*(.51*glow(h-.23,110.)+.38*glow(d.x+.71,51.));
}
float beam(float d){return .88*glow(d,330.)+.22*glow(d,72.)+.064*glow(d,13.);}
void main(){
 vec2 p=(uv-vec2(.465,.51))*vec2(4.5,3.);
 float x=p.x,y=p.y-.04;
 vec3 o=local(vec3(0.,0.,4.48+.21*sin(.73*t)-.32*sin(travel*3.14)));
 vec3 d=local(normalize(vec3(p.x,p.y-.035*sin(.7*t),-4.8)));
 float a,b;vec3 n,m;
 vec3 c=sea*(.034*exp(-dot(p,p)*1.8)+.106*exp(-3.*x*x-130.*pow(abs(p.y+1.05),2.)));
 for(int j=1;j<=4;j++){
   float w=float(j);
   c+=sea*.042*glow(y-.62*sin(x*.98+t*.47+w*.14+travel*4.)+.18*cos(x*2.-t*.29),7.+w);
 }
 float light=mod(t*.79,5.8)-2.6;
 float pulse=glow(x-light,6.);
 float fan=.62+.035*sin(.9*t)+look.y*.04;
 float spread=max(x-.39,0.);
 vec3 ray=vec3(0.);
 for(int j=-1;j<=1;j++){
  float k=float(j);
  float off=y-k*fan*spread;
  vec3 hue=j==1?vec3(.48,.88,1.):j==0?sea:vec3(.34,1.,.76);
  ray+=hue*(beam(off)+.16*beam(off+.026*spread)+.12*beam(off-.043*spread))*(1.12+pulse);
 }
 c+=x<0.?ice*beam(y)*(.87+pulse):ray;
 if(hit(o,d,a,b,n,m)){
  vec3 pos=o+a*d;
  vec3 rd=refract(d,n,1./1.49);
  float fres=pow(1.-abs(dot(n,d)),3.);
  float e=rim(pos,n);
  vec3 glass=studio(reflect(d,n))*(.56+fres)+sea*(.021+.08*fres);
  glass+=ice*(1.45*glow(e,209.)+.21*glow(e-.013,350.))+sea*(.5*glow(e,63.)+.18*glow(e-.028,140.));
  vec3 src=pos;
  float intensity=.78;
  for(int j=0;j<3;j++){
   vec3 start=src+rd*.0006;
   if(!hit(start,rd,a,b,n,m))break;
   src=start+b*rd;
   float dist=rim(src,m);
   vec3 outRay=refract(rd,-m,1.49);
   glass+=intensity*(sea*(glow(dist,73.)+.2*glow(dist,11.))+ice*.65*glow(dist,290.));
   if(dot(outRay,outRay)>.01){glass+=intensity*studio(outRay);intensity*=.28;}
   rd=reflect(rd,m);intensity*=.72;
  }
  glass+=sea*.13*glow(pos.y+.35*pos.x+.35,9.);
  c=c*.45+glass*vec3(.95,.82,.88)+sea*beam(y+.05*sin(x*4.+t*.6))*.62;
 }
 for(int j=-1;j<=1;j+=2){
  float r=length(vec2(x-float(j)*.39,y));
  c+=ice*(.74+pulse)*(.022/(r+.005)+.30*exp(-20.*r));
 }
 c*=smoothstep(0.,.17,uv.x)*(1.-smoothstep(.90,1.,uv.x));
 pixel=vec4(1.-exp(-c*1.42),1.);
}`;
  const dustVertex = `#version 300 es
uniform float t, travel;
uniform vec2 look;
out float alpha;
float noise(float x){return fract(sin(x*79.731)*3426.73);}
void main(){
 float id=float(gl_VertexID)+1.;
 float z=.6+noise(id+7.)*1.6;
 float x=fract(noise(id)+t*.032/z);
 float y=(noise(id+31.)-.5)*.72+.02*sin(t+id);
 if(mod(id,3.)<1.)y=(mod(floor(id/3.),3.)-1.)*.94*max(x-.55,0.)+.012*sin(id+t);
 vec2 p=vec2(x,y+.523)+look*.016/z;
 gl_Position=vec4(p*2.-1.,0.,1.);
 gl_PointSize=2.4/z;
 alpha=(.17+.46*noise(id+3.))*smoothstep(.10,.35,x)*(1.-smoothstep(.80,1.,x));
}`;
  const dustFrag = `#version 300 es
precision highp float;in float alpha;out vec4 pixel;
void main(){pixel=vec4(.48,1.,.88,alpha*(1.-smoothstep(.12,.5,length(gl_PointCoord-.5))));}`;
  function program(v, f) {
    const pr = gl.createProgram();
    for (const [kind, code] of [
      [gl.VERTEX_SHADER, v],
      [gl.FRAGMENT_SHADER, f],
    ]) {
      const shader = gl.createShader(kind);
      gl.shaderSource(shader, code);
      gl.compileShader(shader);
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS))
        throw Error(gl.getShaderInfoLog(shader));
      gl.attachShader(pr, shader);
      gl.deleteShader(shader);
    }
    gl.linkProgram(pr);
    if (!gl.getProgramParameter(pr, gl.LINK_STATUS))
      throw Error(gl.getProgramInfoLog(pr));
    return {
      pr,
      t: gl.getUniformLocation(pr, "t"),
      travel: gl.getUniformLocation(pr, "travel"),
      look: gl.getUniformLocation(pr, "look"),
    };
  }
  // Project the eight mesh triangles through the same camera as the glass rays.
  const meshVertex = `#version 300 es
precision highp float;
uniform float t, travel;
uniform vec2 look;
${frag.slice(frag.indexOf("mat2 rot"), frag.indexOf("bool hit"))}
out vec3 bary;
void main(){
 const int faces[24]=int[24](0,1,2,3,5,4,0,3,4,0,4,1,1,4,5,1,5,2,2,5,3,2,3,0);
 int i=faces[gl_VertexID];
 vec3 q=vec3(i%3==0?0.:i%3==1?-.92376:.92376,i%3==0?1.01:-.59,i<3?.34:-.34);
 mat3 view=transpose(mat3(local(vec3(1,0,0)),local(vec3(0,1,0)),local(vec3(0,0,1))));
 q=view*q;
 float depth=4.48+.21*sin(.73*t)-.32*sin(travel*3.14)-q.z;
 vec2 screen=(q.xy*4.8/depth+vec2(0.,.035*sin(.7*t)))/vec2(4.5,3.)+vec2(.465,.51);
 gl_Position=vec4((screen*2.-1.)*depth,0.,depth);
 bary=vec3(0.);bary[gl_VertexID%3]=1.;
}`;
  const meshFrag = `#version 300 es
 precision highp float;
 in vec3 bary;out vec4 pixel;
 void main(){
 vec3 edge=smoothstep(vec3(0.),fwidth(bary)*1.35,bary);
 float line=1.-min(edge.x,min(edge.y,edge.z));
 pixel=vec4(.42,1.,.88,line*(gl_FrontFacing?.26:.075));
 }`;
  let glass, dust, mesh;
  try {
    glass = program(vertex, frag);
    mesh = program(meshVertex, meshFrag);
    dust = program(dustVertex, dustFrag);
  } catch (e) {
    console.warn(e);
    return;
  }
  let x = 0,
    y = 0,
    tx = 0,
    ty = 0,
    last = 0,
    time = 0,
    id = 0,
    visible = false,
    paused = false;
  const lens = document.querySelector("#lens"),
    chapter = document.querySelector("#chapter"),
    journey = document.querySelector("#journey");
  let travel = 0,
    stage = 0,
    prev = -1,
    slow = 0;
  const captions = [
    "Scroll to trace a claim ↓",
    "01   Interpret the claim",
    "02   Recalculate from the rows",
    "03   Inspect the evidence",
    "04   Check the verdict",
  ];
  function positionScene() {
    const replay = location.hash === "#investigation";
    const parent = replay ? lens : hero;
    if (host.parentElement !== parent) parent.prepend(host);
  }
  document.addEventListener("camera", (e) => {
    stage = e.detail;
    positionScene();
  });
  addEventListener("hashchange", positionScene);
  positionScene();
  function draw(now) {
    id = requestAnimationFrame(draw);
    if (now - last < 33) return;
    if (last && now - last > 95) slow = Math.min(12, slow + 1);
    const target =
      host.parentElement === lens
        ? (stage + 1) / 5
        : Math.max(
            0,
            Math.min(
              1,
              -journey.getBoundingClientRect().top /
                Math.max(1, journey.offsetHeight - hero.offsetHeight),
            ),
          );
    travel += (target - travel) * 0.105;
    const index = Math.round(target * 4);
    if (index !== prev) {
      chapter.textContent = captions[index];
      chapter.animate(
        [
          { opacity: 0, transform: "translateY(7px)" },
          { opacity: 1, transform: "none" },
        ],
        { duration: 350 },
      );
      prev = index;
    }
    time += Math.min(50, now - last) / 1000;
    last = now;
    x += (tx - x) * 0.075;
    y += (ty - y) * 0.075;
    const w = Math.min(
      slow >= 6 ? 640 : 1250,
      Math.round(host.clientWidth * Math.min(devicePixelRatio, 1.45)),
    );
    if (!w) return;
    if (canvas.width !== w) {
      canvas.width = w;
      canvas.height = Math.round(w / 1.5);
      gl.viewport(0, 0, w, canvas.height);
    }
    for (const p of [glass, mesh, dust]) {
      gl.useProgram(p.pr);
      gl.uniform1f(p.t, time);
      gl.uniform1f(p.travel, travel);
      gl.uniform2f(p.look, x, y);
      if (p === glass) {
        gl.disable(gl.BLEND);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
      } else {
        gl.enable(gl.BLEND);
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE);
        if (p === mesh) gl.drawArrays(gl.TRIANGLES, 0, 24);
        else gl.drawArrays(gl.POINTS, 0, slow >= 6 ? 100 : 420);
      }
    }
    host.classList.add("rendered");
    journey.classList.add("cinema");
  }
  const pause = document.getElementById("motion");
  function resume() {
    cancelAnimationFrame(id);
    const fallback = motion.matches || small.matches || gl.isContextLost();
    pause.hidden = fallback;
    if (fallback) host.classList.remove("rendered");
    if (!fallback && !paused && visible && !document.hidden)
      id = requestAnimationFrame(draw);
  }
  pause.onclick = () => {
    paused = !paused;
    pause.textContent = paused ? "▶" : "Ⅱ";
    pause.setAttribute(
      "aria-label",
      paused ? "Play prism animation" : "Pause prism animation",
    );
    hero.classList.toggle("still", paused);
    resume();
  };
  hero.addEventListener("pointermove", (e) => {
    const r = host.getBoundingClientRect();
    tx = Math.max(-1, Math.min(1, (2 * (e.clientX - r.left)) / r.width - 1));
    ty = 1 - (2 * (e.clientY - r.top)) / r.height;
  });
  hero.addEventListener("pointerleave", () => {
    tx = ty = 0;
  });
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    resume();
  }).observe(host);
  document.addEventListener("visibilitychange", resume);
  motion.addEventListener("change", resume);
  small.addEventListener("change", resume);
  canvas.addEventListener("webglcontextlost", resume);
  resume();
})();
