/* Copiado do Fluxo (fluxo-app-telas/midia/ondas.js, 04/12/2026). Mudancas para o FTC_CAD (procure "FTC_CAD"): sem video pronto (PRONTOS vazio;
   enquanto gera, as ondas aparecem ao vivo), banco 'ftccad-ondas' no lugar de 'fluxo-ondas' e, sem o modo de qualidade fixa, gera com taxa variavel.
   Ao trazer uma versao nova do Fluxo, repetir so isso. */
/* Ondas: o fundo padrão do Fluxo. O app guarda a animação como vídeo e só toca. O vídeo não tem cor: guarda a claridade da onda (e, no canal azul, o quanto o tom varia);
   a cor escolhida entra na hora de tocar, por um filtro. Trocar de cor não gera nada. Só gera de novo se mudar efeito, quadros por segundo ou resolução.
   1º passo do desenho: as ondas num quadro pequeno (200 de largura), onde a conta pesada quase não custa; 2º: amplia suave e põe a cor. */
const Ondas=(()=>{
const AQUI=document.currentScript.src.replace(/[^/]*$/,'');
const V=`#version 300 es
in vec2 a;out vec2 u;void main(){u=a*.5+.5;gl_Position=vec4(a,0.,1.);}`;
/* um programa por efeito (os cinco juntos levavam 40 s pra placa de vídeo preparar na primeira vez) */
const F1=n=>`#version 300 es
#define modo ${n}
precision highp float;in vec2 u;out vec4 o;uniform float t,asp;
vec4 pm(vec4 x){x=mod(x,289.);return mod((x*34.+1.)*x,289.);}
float sn(vec3 v){const vec2 C=vec2(1./6.,1./3.);vec3 i=floor(v+dot(v,C.yyy)),x0=v-i+dot(i,C.xxx),g=step(x0.yzx,x0.xyz),l=1.-g,i1=min(g,l.zxy),i2=max(g,l.zxy),
 x1=x0-i1+C.x,x2=x0-i2+C.y,x3=x0-.5;vec4 p=pm(pm(pm(i.z+vec4(0.,i1.z,i2.z,1.))+i.y+vec4(0.,i1.y,i2.y,1.))+i.x+vec4(0.,i1.x,i2.x,1.));
 vec4 j=p-49.*floor(p/49.),x_=floor(j/7.),y_=floor(j-7.*x_),x=(x_*2.+.5)/7.-1.,y=(y_*2.+.5)/7.-1.,h=1.-abs(x)-abs(y),b0=vec4(x.xy,y.xy),b1=vec4(x.zw,y.zw),
 s0=floor(b0)*2.+1.,s1=floor(b1)*2.+1.,sh=-step(h,vec4(0.)),a0=b0.xzyw+s0.xzyw*sh.xxyy,a1=b1.xzyw+s1.xzyw*sh.zzww;
 vec3 g0=vec3(a0.xy,h.x),g1=vec3(a0.zw,h.y),g2=vec3(a1.xy,h.z),g3=vec3(a1.zw,h.w);vec4 n=1.79284291400159-.85373472095314*vec4(dot(g0,g0),dot(g1,g1),dot(g2,g2),dot(g3,g3));
 vec4 m=max(.5-vec4(dot(x0,x0),dot(x1,x1),dot(x2,x2),dot(x3,x3)),0.);m*=m;return 105.*dot(m*m,vec4(dot(g0*n.x,x0),dot(g1*n.y,x1),dot(g2*n.z,x2),dot(g3*n.w,x3)));}
/* cada efeito devolve a altura da onda num ponto; a luz sai da inclinação dela */
float S(vec2 p,float z){return sn(vec3(p,z));}
#if modo==1
vec4 g4(float j,vec4 ip){vec4 p,s;p.xyz=floor(fract(vec3(j)*ip.xyz)*7.)*ip.z-1.;p.w=1.5-dot(abs(p.xyz),vec3(1.));s=vec4(lessThan(p,vec4(0.)));p.xyz+=(s.xyz*2.-1.)*s.www;return p;}
float s4(vec4 v){const vec4 C=vec4(.138196601125011,.276393202250021,.414589803375032,-.447213595499958);vec4 i=floor(v+dot(v,vec4(.309016994374947))),x0=v-i+dot(i,C.xxxx),i0;
 vec3 X=step(x0.yzw,x0.xxx),Y=step(x0.zww,x0.yyz);i0.x=X.x+X.y+X.z;i0.yzw=1.-X;i0.y+=Y.x+Y.y;i0.zw+=1.-Y.xy;i0.z+=Y.z;i0.w+=1.-Y.z;
 vec4 i3=clamp(i0,0.,1.),i2=clamp(i0-1.,0.,1.),i1=clamp(i0-2.,0.,1.),x1=x0-i1+C.xxxx,x2=x0-i2+C.yyyy,x3=x0-i3+C.zzzz,x4=x0+C.wwww;i=mod(i,289.);
 float j0=pm(pm(pm(pm(vec4(i.w))+i.z)+i.y)+i.x).x;vec4 j1=pm(pm(pm(pm(i.w+vec4(i1.w,i2.w,i3.w,1.))+i.z+vec4(i1.z,i2.z,i3.z,1.))+i.y+vec4(i1.y,i2.y,i3.y,1.))+i.x+vec4(i1.x,i2.x,i3.x,1.));
 vec4 ip=vec4(1./294.,1./49.,1./7.,0.),p0=g4(j0,ip),p1=g4(j1.x,ip),p2=g4(j1.y,ip),p3=g4(j1.z,ip),p4=g4(j1.w,ip),n=1.79284291400159-.85373472095314*vec4(dot(p0,p0),dot(p1,p1),dot(p2,p2),dot(p3,p3));
 p0*=n.x;p1*=n.y;p2*=n.z;p3*=n.w;p4*=1.79284291400159-.85373472095314*dot(p4,p4);vec3 m0=max(.6-vec3(dot(x0,x0),dot(x1,x1),dot(x2,x2)),0.);vec2 m1=max(.6-vec2(dot(x3,x3),dot(x4,x4)),0.);m0*=m0;m1*=m1;
 return 49.*(dot(m0*m0,vec3(dot(p0,x0),dot(p1,x1),dot(p2,x2)))+dot(m1*m1,vec2(dot(p3,x3),dot(p4,x4))));}
/* t = ângulo da volta (0 a 2 pi); L = quanto o ruído anda no tempo em uma volta */
float V(vec2 p,float L,float o){return s4(vec4(p,vec2(cos(t),sin(t))*L/6.2831853+vec2(o,o*1.7)));}
#endif
float alt(vec2 p){
#if modo==0
 {                                          /* manchas: o jeito do vídeo original, só que sem repetir */
  return .5+.34*S(p*.72+vec2(t*.02,0.),t*.085)+.2*S(p*1.05+vec2(7.,-t*.02),t*.1);}
#else
 #if modo!=1
 vec2 q=vec2(S(p*.5,t*.045),S(p*.5+vec2(5.2,1.3),t*.045+9.));
#endif
#if modo==1
 {vec2 q=vec2(V(p*.5,5.,0.),V(p*.5+vec2(5.2,1.3),5.,9.)),r=p+.26*q;   /* água: ondas compridas na diagonal, com a crista macia; cada onda passa um número inteiro de vezes por volta */
  float o=sin(dot(r,vec2(.55,1.7))*1.7+q.x*.7-t*5.),o2=sin(dot(r,vec2(1.1,1.5))*2.3+q.y*.8-t*4.+2.);
  return .48+.17*V(r*vec2(.4,.6),5.5,4.)+.205*o+.11*o2;}
#elif modo==2
 {vec2 r=p+.2*q;                              /* seda: dobras largas de tecido, um lado na luz e o outro na sombra */
  float f=r.x*.95+r.y*1.25+.75*S(r*vec2(.35,.3),t*.035)-t*.06,g=sin(f*2.1),g2=sin(f*3.7+q.y*1.2+1.);return .46+.27*g*(.75+.25*g)+.1*g2;}
#elif modo==3
 {float h=.18;                                /* camadas: morros de onda um na frente do outro, com a borda ora nítida ora macia */
  for(int i=0;i<4;i++){float k=float(i),y=.95-k*.55+.3*S(vec2(p.x*.38+k*3.7-t*(.012+.006*k),k*9.),t*.05+k)+.09*sin(p.x*1.1+k*2.+t*.12);
   float b=.1+.34*(.5+.5*S(vec2(p.x*.45+k*5.,k*2.+20.),t*.06));float m=smoothstep(b,-b,p.y-y);h=mix(h,.14+.17*k+.36*smoothstep(-.75,.1,p.y-y),m);}return h;}
#else
 vec2 r=p+vec2(.5,.28)*q;                                /* correnteza: fios compridos correndo de lado */
 return .48+.26*S(vec2(r.x*.3-t*.02,r.y*1.25),t*.035)+.1*S(vec2(r.x*.4-t*.03,r.y*2.3+4.),t*.04);
#endif
#endif
}
void main(){vec2 p=(u-.5)*vec2(asp,1.)*1.35;o=vec4(alt(p),0.,
#if modo==1
 .5+.5*V(p*.35+vec2(11.,3.),3.8,2.)
#else
 .5+.5*sn(vec3(p*.35+vec2(11.,3.),t*.03))
#endif
 ,1.);}`;
/* a luz sai da inclinação: compara cada ponto com os vizinhos */
const FL=`#version 300 es
precision highp float;in vec2 u;out vec4 o;uniform sampler2D s;uniform vec2 ts;uniform float asp;
void main(){vec2 x=1./ts;vec4 k=texture(s,u);float l=texture(s,u-vec2(x.x,0.)).x,r=texture(s,u+vec2(x.x,0.)).x,b=texture(s,u-vec2(0.,x.y)).x,c=texture(s,u+vec2(0.,x.y)).x;
 vec2 d=vec2(r-l,c-b)/(2.*x*vec2(asp,1.)*1.35);o=vec4(k.x,dot(d,normalize(vec2(-.5,1.))),k.z,1.);}`;
const F2=`#version 300 es
precision highp float;in vec2 u;out vec4 o;uniform sampler2D s;uniform vec2 ts,nor;uniform vec3 D,K,Z;uniform float sem,grao;
vec4 cub(vec2 uv){vec2 x=uv*ts-.5,f=fract(x);x-=f;vec2 w0=(1.-f)*(1.-f)*(1.-f)/6.,w1=(4.-6.*f*f+3.*f*f*f)/6.,w2=(1.+3.*f+3.*f*f-3.*f*f*f)/6.,w3=f*f*f/6.;
 vec2 g0=w0+w1,g1=w2+w3,a=(x-.5+w1/g0)/ts,b=(x+1.5+w3/g1)/ts;
 return g0.y*(g0.x*texture(s,a)+g1.x*texture(s,vec2(b.x,a.y)))+g1.y*(g0.x*texture(s,vec2(a.x,b.y))+g1.x*texture(s,b));}
float al(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
void main(){vec4 k=cub(u);float v=.5+(k.x+k.y*.1-nor.x)*nor.y,a=v-.5;v=.5+a/pow(1.+pow(abs(a)/.56,5.),.2);   /* mesma distribuição de claro e escuro do vídeo original, sem estourar nas pontas */
 vec3 c=D+K*v+Z*(k.z-.5);c+=(al(gl_FragCoord.xy+sem)+al(gl_FragCoord.xy+sem+71.7)-1.)*grao/255.;o=vec4(c,1.);}`;
/* meio e ganho de cada efeito, medidos */
const NOR=[[.494,1.42],[.486,1.26],[.496,1.32],[.51,1.37],[.479,1.84]];
/* ---- cor: em OKLCH (claridade que o olho vê), pra toda cor ficar com o mesmo claro/escuro ---- */
const lin=v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4,gam=v=>v<=.0031308?v*12.92:1.055*v**(1/2.4)-.055;
function lch(hx){const [r,g,b]=[1,3,5].map(i=>lin(parseInt(hx.slice(i,i+2),16)/255)),l=Math.cbrt(.4122214708*r+.5363325363*g+.0514459929*b),m=Math.cbrt(.2119034982*r+.6806995451*g+.1073969566*b),s=Math.cbrt(.0883024619*r+.2817188376*g+.6299787005*b),
  L=.2104542553*l+.793617785*m-.0040720468*s,A=1.9779984951*l-2.428592205*m+.4505937099*s,B=.0259040371*l+.7827717662*m-.808675766*s;return [L,Math.hypot(A,B),Math.atan2(B,A)];}
function rgb(L,C,h){for(;;C*=.94){const A=C*Math.cos(h),B=C*Math.sin(h),l=(L+.3963377774*A+.2158037573*B)**3,m=(L-.1055613458*A-.0638541728*B)**3,s=(L-.0894841775*A-1.291485548*B)**3,
  c0=0;let c=[4.0767416621*l-3.3077115913*m+.2309699292*s,-1.2684380046*l+2.6097574011*m-.3413193965*s,-.0041960863*l-.7034186147*m+1.707614701*s];if(C<.002||c.every(v=>v>-.0005&&v<1))return c.map(v=>gam(Math.min(1,Math.max(0,v))));}}
/* escuro, claro e variação de tom da cor escolhida (cor = D + K*claridade + Z*tom). A cor é posta como no vídeo original: a cor inteira, na claridade da onda */
const naLuz=(hx,Y)=>{let c=[1,3,5].map(i=>parseInt(hx.slice(i,i+2),16)/255);const l=c=>.3*c[0]+.59*c[1]+.11*c[2],d=Y-l(c);c=c.map(v=>v+d);const L=l(c),n=Math.min(...c),x=Math.max(...c);
  if(n<0)c=c.map(v=>L+(v-L)*L/(L-n));if(x>1)c=c.map(v=>L+(v-L)*(1-L)/(x-L));return '#'+c.map(v=>Math.round(Math.max(0,Math.min(1,v))*255).toString(16).padStart(2,'0')).join('');};
/* tema claro: as mesmas ondas, claras */
let CLARO=false;
function tons(hx){const P=(CLARO?[.83,.965]:[.126,.298]).map(Y=>lch(naLuz(hx,Y))),G=Math.PI/180,f=g=>P.map(([L,C,h])=>rgb(L,C,h+g*G)),[a0,a1]=f(6),[b0,b1]=f(-6),m=(x,y)=>x.map((v,i)=>(v+y[i])/2),D=m(a0,b0),T=m(a1,b1);
  return {D,K:T.map((v,i)=>v-D[i]),Z:D.map((_,i)=>(b0[i]-a0[i]+b1[i]-a1[i])/2)};}
/* o vídeo sem cor: claridade nos três canais, tom só no azul */
const NEU={D:[.13,.13,.13],K:[.72,.72,.72],Z:[0,0,.2]};
/* a matriz do filtro que põe a cor no vídeo sem cor */
const matriz=c=>[0,1,2].map(i=>{const b=c.Z[i]/.2,a=c.K[i]/.72-b;return [a/2,a/2,b,0,c.D[i]-c.K[i]*.13/.72].map(v=>+v.toFixed(5));}).concat([[0,0,0,1,0]]);
function motor(cv){const g=cv.getContext('webgl2',{alpha:false,antialias:false,powerPreference:'low-power'});if(!g||!g.getExtension('EXT_color_buffer_float'))return null;
  const prog=f=>{const p=g.createProgram();[[g.VERTEX_SHADER,V],[g.FRAGMENT_SHADER,f]].forEach(([t,s])=>{const x=g.createShader(t);g.shaderSource(x,s);g.compileShader(x);if(!g.getShaderParameter(x,g.COMPILE_STATUS))console.error(g.getShaderInfoLog(x));g.attachShader(p,x);});
    g.bindAttribLocation(p,0,'a');g.linkProgram(p);const U={};for(let i=0;i<g.getProgramParameter(p,g.ACTIVE_UNIFORMS);i++){const n=g.getActiveUniform(p,i).name;U[n]=g.getUniformLocation(p,n);}return [p,U];};
  const P1=[],[p2,u2]=prog(F2),[pl,ul]=prog(FL),b=g.createBuffer();g.bindBuffer(g.ARRAY_BUFFER,b);g.bufferData(g.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),g.STATIC_DRAW);g.enableVertexAttribArray(0);g.vertexAttribPointer(0,2,g.FLOAT,false,0,0);
  const alvo=()=>({tx:g.createTexture(),fb:g.createFramebuffer()}),A=alvo(),B=alvo();let tw=0,th=0;
  return (cor,t,modo,op={})=>{const W=cv.width,H=cv.height,w=200,h=Math.max(8,Math.round(200*H/W)),c=cor?tons(cor):NEU,[p1,u1]=P1[modo]||(P1[modo]=prog(F1(modo)));
    if(w!==tw||h!==th){tw=w;th=h;for(const T of [A,B]){g.bindTexture(g.TEXTURE_2D,T.tx);g.texImage2D(g.TEXTURE_2D,0,g.RGBA16F,w,h,0,g.RGBA,g.HALF_FLOAT,null);[g.TEXTURE_MIN_FILTER,g.TEXTURE_MAG_FILTER].forEach(k=>g.texParameteri(g.TEXTURE_2D,k,g.LINEAR));[g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T].forEach(k=>g.texParameteri(g.TEXTURE_2D,k,g.CLAMP_TO_EDGE));
      g.bindFramebuffer(g.FRAMEBUFFER,T.fb);g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,T.tx,0);}}
    g.bindTexture(g.TEXTURE_2D,null);g.bindFramebuffer(g.FRAMEBUFFER,A.fb);g.viewport(0,0,w,h);g.useProgram(p1);g.uniform1f(u1.asp,W/H);g.uniform1f(u1.t,t);g.drawArrays(g.TRIANGLES,0,3);
    if(op.mi>0){g.enable(g.BLEND);g.blendColor(0,0,0,op.mi);g.blendFunc(g.CONSTANT_ALPHA,g.ONE_MINUS_CONSTANT_ALPHA);g.uniform1f(u1.t,op.tb);g.drawArrays(g.TRIANGLES,0,3);g.disable(g.BLEND);}   /* fim da volta: mistura com as ondas do começo */
    g.bindFramebuffer(g.FRAMEBUFFER,B.fb);g.bindTexture(g.TEXTURE_2D,A.tx);g.useProgram(pl);g.uniform2f(ul.ts,w,h);g.uniform1f(ul.asp,W/H);g.drawArrays(g.TRIANGLES,0,3);
    g.bindFramebuffer(g.FRAMEBUFFER,null);g.bindTexture(g.TEXTURE_2D,B.tx);g.viewport(0,0,W,H);g.useProgram(p2);g.uniform2f(u2.ts,w,h);g.uniform1f(u2.sem,op.sem??7);g.uniform1f(u2.grao,(op.grao??1.1)*(cor?1:4));g.uniform2fv(u2.nor,NOR[modo]);for(const k in c)g.uniform3fv(u2[k],c[k]);g.drawArrays(g.TRIANGLES,0,3);};}
const hexs=c=>'rgb('+c.map(v=>Math.round(v*255))+')';
/* sem placa de vídeo: as mesmas cores, paradas */
const parado=cor=>{const c=tons(cor),p=v=>hexs(c.D.map((x,i)=>x+c.K[i]*v));return `radial-gradient(60% 70% at 25% 30%,${p(.8)},transparent),radial-gradient(50% 60% at 80% 70%,${p(.65)},transparent),${p(.2)}`;};
/* a hora do relógio move as ondas: ao trocar de tela elas continuam de onde estavam */
const MODOS=['manchas','agua','seda','camadas','correnteza'],VOLTA=40,SOBRA=1.6;   /* a volta dura 40 s; o arquivo tem mais 1,6 s iguais ao começo, pra passar de um vídeo pro outro sem salto */
/* o instante das ondas na volta de 40 s (x de 0 a 1); no fim da volta elas viram as do começo */
/* ritmo de cada efeito: uns 2,5 vezes mais lento que o vídeo original (dele, 04/12: "uma das belezas do original é ele ser ativo e não uma imagem") */
const RITMO=[2.15,3.2,3.8,4.8,4.6],volta=(x,m)=>{if(m===1)return [(x+.7)*2*Math.PI,{}];   /* água: volta fechada de verdade, sem mistura */
 const v=Math.max(0,(x-.7)/.3),d=VOLTA*RITMO[m],t=100+x*d;return [t,{tb:t-d,mi:v*v*(3-2*v)}];},instante=()=>(Date.now()/1000%VOLTA)/VOLTA;
/* ---- cópias pequenas ao vivo (prévia e miniatura das Configurações) ---- */
let mini=null;
const minis=()=>{const L=document.querySelectorAll('canvas[data-onda]');if(!L.length||document.hidden)return;
  if(mini===null){const k=document.createElement('canvas');k.width=480;k.height=270;mini={k,f:motor(k)};}
  L.forEach(c=>{if(!mini.f){c.style.background=parado(c.dataset.onda);return;}const m=MODOS.indexOf(c.dataset.modo||'manchas'),[t,o]=volta(instante(),m);mini.f(c.dataset.onda,t,m,o);c.getContext('2d').drawImage(mini.k,0,0,c.width,c.height);});};setInterval(minis,40);
/* ---- ao vivo na tela inteira: só enquanto o vídeo não fica pronto ---- */
function liga(cv,cor,modo,fps=30){const f=motor(cv);let id=0;
  const pinta=()=>{if(!f){cv.style.background=parado(cor);return;}const r=cv.getBoundingClientRect(),w=Math.min(2560,Math.max(16,Math.round(Math.max(r.width,r.height*16/9)*(devicePixelRatio||1)))),h=Math.round(w*9/16);if(cv.width!==w||cv.height!==h){cv.width=w;cv.height=h;}const m=MODOS.indexOf(modo),[t,o]=volta(instante(),m);f(cor,t,m,o);};
  const anda=()=>{clearTimeout(id);if(!cv.isConnected)return;id=setTimeout(anda,1000/fps);if(!document.hidden)pinta();};anda();return {cor(c){cor=c;pinta();},modo(m){modo=m;pinta();}};}
/* ---- gera o vídeo uma vez (codificador da placa de vídeo) e monta o arquivo .mp4 ---- */
const u8=(...a)=>new Uint8Array(a),u16=(...a)=>u8(...a.flatMap(v=>[v>>8&255,v&255])),u32=(...a)=>u8(...a.flatMap(v=>[v>>>24&255,v>>>16&255,v>>>8&255,v&255])),tx4=s=>u8(...[...s].map(c=>c.charCodeAt(0)));
const junta=L=>{const r=new Uint8Array(L.reduce((n,x)=>n+x.length,0));let k=0;for(const x of L){r.set(x,k);k+=x.length;}return r;};
const cx=(n,...c)=>{const b=junta(c);return junta([u32(b.length+8),tx4(n),b]);},z=n=>new Uint8Array(n),MZ=u32(65536,0,0,0,65536,0,0,0,0x40000000);
function mp4(am,w,h,fps,desc,cs){const n=am.length,D=n*512,E=fps*512,ch=am.map((a,i)=>a.k?i+1:0).filter(Boolean),tam=am.reduce((s,a)=>s+a.d.length,0),ftyp=cx('ftyp',tx4('isom'),u32(512),tx4('isomiso2avc1mp41'));
  const moov=off=>cx('moov',cx('mvhd',u32(0,0,0,E,D,65536,0,0,0),MZ,z(24),u32(2)),cx('trak',cx('tkhd',u32(3,0,0,1,0,D,0,0,0,0),MZ,u32(w*65536,h*65536)),
    cx('mdia',cx('mdhd',u32(0,0,0,E,D),u16(0x55c4,0)),cx('hdlr',u32(0,0),tx4('vide'),z(12),u8(118,0)),cx('minf',cx('vmhd',u32(1,0,0)),cx('dinf',cx('dref',u32(0,1),cx('url ',u32(1)))),
     cx('stbl',cx('stsd',u32(0,1),cx('avc1',z(6),u16(1),z(16),u16(w,h),u32(0x480000,0x480000,0),u16(1),z(32),u16(24,65535),cx('avcC',desc),cx('colr',tx4('nclx'),u16(1,13,cs.mat),u8(cs.full?128:0)))),
      cx('stts',u32(0,1,n,512)),cx('stss',u32(0,ch.length,...ch)),cx('stsc',u32(0,1,1,n,1)),cx('stsz',u32(0,0,n,...am.map(a=>a.d.length))),cx('stco',u32(0,1,off)))))));
  const m=moov(ftyp.length+moov(0).length+8);return new Blob([ftyp,m,u32(tam+8),tx4('mdat'),...am.map(a=>a.d)],{type:'video/mp4'});}
async function grava({modo,w,h,fps,q=26,gr=1.1,seg=VOLTA+SOBRA},prog,vale=()=>true){const cv=new OffscreenCanvas(w,h),f=motor(cv);if(!f||!self.VideoEncoder)return null;
  const N=VOLTA*fps,NF=Math.round(seg*fps),am=[];let desc=null,cs={mat:1,full:false},erro=null,cfg=null;
  for(const codec of ['avc1.640033','avc1.640034','avc1.64003c'])for(const hw of ['prefer-hardware','no-preference']){const c={codec,width:w,height:h,framerate:fps,bitrateMode:'quantizer',latencyMode:'realtime',hardwareAcceleration:hw,avc:{format:'avc'}};try{if(!cfg&&(await VideoEncoder.isConfigSupported(c)).supported)cfg=c;}catch(e){}}
  /* FTC_CAD: sem o modo de qualidade fixa (codificador sem placa de video), gera com taxa variavel alta em vez de ficar ao vivo para sempre */
  if(!cfg)for(const codec of ['avc1.640033','avc1.640034','avc1.64003c']){const c={codec,width:w,height:h,framerate:fps,bitrateMode:'variable',bitrate:Math.round(w*h*fps*.05),latencyMode:'quality',avc:{format:'avc'}};try{if(!cfg&&(await VideoEncoder.isConfigSupported(c)).supported)cfg=c;}catch(e){}}
  if(!cfg)return null;self.ultCfg=cfg;
  const en=new VideoEncoder({error:e=>{erro=e;},output:(c,m)=>{const k=m&&m.decoderConfig;if(k&&k.description&&!desc){desc=new Uint8Array(k.description.slice?k.description.slice(0):k.description);const q=k.colorSpace||{};cs={mat:{bt709:1,smpte170m:6,bt470bg:5,'bt2020-ncl':9}[q.matrix]||1,full:!!q.fullRange};}
    const d=new Uint8Array(c.byteLength);c.copyTo(d);am.push({d,k:c.type==='key'});}});en.configure(cfg);
  for(let i=0;i<NF;i++){if(erro||!vale()){en.close();return null;}const [t,o]=volta(i%N/N,MODOS.indexOf(modo));
    f(null,t,MODOS.indexOf(modo),{...o,grao:gr,sem:7});
    const fr=new VideoFrame(cv,{timestamp:Math.round(i*1e6/fps),duration:Math.round(1e6/fps)});en.encode(fr,cfg.bitrateMode==='quantizer'?{keyFrame:i===0,avc:{quantizer:q}}:{keyFrame:i===0});fr.close();
    if(prog&&i%15===0)prog(i/NF);while(en.encodeQueueSize>5)await new Promise(r=>setTimeout(r,2));if(i%8===0)await new Promise(r=>setTimeout(r));}
  await en.flush();en.close();return erro||!desc?null:mp4(am,w,h,fps,desc,cs);}
/* ---- guarda os prontos neste PC (os 12 últimos) ---- */
const bd=()=>new Promise((ok,no)=>{const r=indexedDB.open('ftccad-ondas',1)/* FTC_CAD */;r.onupgradeneeded=()=>r.result.createObjectStore('v');r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error);});
const op=async(m,f)=>{try{const b=await bd();return await new Promise((ok,no)=>{const q=f(b.transaction('v',m).objectStore('v'));q.onsuccess=()=>ok(q.result);q.onerror=()=>no(q.error);});}catch(e){return null;}};
async function guarda(k,blob){await op('readwrite',s=>s.put({blob,em:Date.now()},k));const ks=await op('readonly',s=>s.getAllKeys())||[],vs=await op('readonly',s=>s.getAll())||[];
  ks.map((x,i)=>[x,vs[i].em]).sort((a,b)=>b[1]-a[1]).slice(12).forEach(([x])=>op('readwrite',s=>s.delete(x)));}
const RES={720:[1280,720],1080:[1920,1080],1440:[2560,1440],2160:[3840,2160]};
/* o que vale pra "igual à tela" */
const telaRes=()=>{const a=screen.height*(devicePixelRatio||1);return a>1500?2160:a>1100?1440:a>760?1080:720;};
/* ---- o fundo: se já tem o vídeo pronto, toca; senão, mostra ao vivo, gera e troca ---- */
/* o padrão já vem dentro do app: ninguém espera gerar */
const PADRAO='v12|agua|1920|30',PRONTOS={};   /* FTC_CAD: nada vem pronto (o catalogo.html ficaria 3,3 MB maior); cada PC gera o seu */
/* quantas vezes por segundo a tela se atualiza (medido): mais quadros que isso não aparecem */
const telaHz=new Promise(ok=>{const L=[];let a=0;const f=n=>{if(a)L.push(n-a);a=n;if(L.length<40)requestAnimationFrame(f);else{L.sort((x,y)=>x-y);const hz=1000/L[20];ok([60,75,90,100,120,144,165,180,200,240,360].reduce((x,y)=>Math.abs(y-hz)<Math.abs(x-hz)?y:x));}};setTimeout(()=>requestAnimationFrame(f),800);});
const opFps=hz=>['24','30','60'].concat(hz>60?[hz+'']:[]);
const EST={};let vez=0;
const quadro=v=>new Promise(r=>{if(v.requestVideoFrameCallback)v.requestVideoFrameCallback(()=>r());else v.addEventListener('playing',r,{once:true});setTimeout(r,3000);});
/* põe uma camada nova por cima e só tira a velha depois que a nova apareceu inteira: trocar de efeito ou de cor não pisca */
function entra(bx,cam,ms=700){cam.style.cssText+=';position:absolute;inset:0;opacity:0;transition:opacity '+ms+'ms linear';bx.append(cam);cam.getBoundingClientRect();cam.style.opacity=1;
  const velhas=[...bx.children].filter(x=>x!==cam);setTimeout(()=>velhas.forEach(x=>{x.querySelectorAll('video').forEach(v=>{v.pause();if(v.src.startsWith('blob:'))URL.revokeObjectURL(v.src);});x.remove();}),bx.children.length>1?ms+60:0);}
const novoV=(src,loop)=>{const v=document.createElement('video');Object.assign(v,{src,loop,muted:true,playsInline:true,preload:'auto'});v.style.cssText='position:absolute;inset:0;width:100%;height:100%;object-fit:cover';return v;};
/* dois tocadores do mesmo arquivo: quando a volta acaba, o outro começa do zero e aparece aos poucos por cima */
let nf=0;function dupla(u,cor){const cam=document.createElement('div'),a=novoV(u,false),b=novoV(u,false);let cur=a,out=b,trocando=false;
  /* o filtro (que não muda nada) faz a placa desenhar o vídeo junto com o resto; pelo caminho próprio de vídeo da Intel ele pisca com coisas por cima */
  const dentro=document.createElement('div');dentro.style.cssText='position:absolute;inset:0;isolation:isolate;filter:saturate(1.001)';
  if(cor){const id='ondacor'+(++nf);cam.insertAdjacentHTML('beforeend',`<svg width="0" height="0" style="position:absolute"><filter id="${id}" x="0" y="0" width="1" height="1" color-interpolation-filters="sRGB"><feColorMatrix type="matrix"/></filter></svg>`);
    const fe=cam.querySelector('feColorMatrix'),poe=M=>fe.setAttribute('values',M.flat().join(' '));let M=matriz(tons(cor)),id2=0;poe(M);dentro.style.filter=`url(#${id})`;
    cam.pinta=(c,ms=240)=>{const A=M,B=matriz(tons(c)),t0=performance.now();cancelAnimationFrame(id2);const anda=()=>{const x=ms>0?Math.max(0,Math.min(1,(performance.now()-t0)/ms)):1;M=A.map((l,i)=>l.map((v,j)=>v+(B[i][j]-v)*x));poe(M);if(x<1)id2=requestAnimationFrame(anda);};anda();};}
  out.style.opacity=0;dentro.append(a,b);cam.append(dentro);
  /* o segundo fica parado no meio segundo; quando o primeiro chega nesse mesmo quadro da volta seguinte, o segundo sai andando junto: as duas imagens são iguais na passagem */
  const PT=.5;b.addEventListener('loadeddata',()=>{b.currentTime=PT;},{once:true});
  const vira=()=>{if(trocando||cam.parado)return;trocando=true;const v=out,o=cur,larga=async()=>{v.style.transition='none';v.style.opacity=0;v.style.zIndex=1;o.style.zIndex=0;v.play().catch(()=>{});await quadro(v);
      v.style.transition='opacity 250ms linear';v.getBoundingClientRect();v.style.opacity=1;cur=v;out=o;setTimeout(()=>{o.pause();o.currentTime=PT;o.style.transition='none';o.style.opacity=0;trocando=false;},320);};
    const olha=(n,m)=>{if(!m||m.mediaTime>=VOLTA+PT-.04||o.ended)larga();else o.requestVideoFrameCallback(olha);};if(o.ended||!o.requestVideoFrameCallback)larga();else o.requestVideoFrameCallback(olha);};
  for(const v of [a,b]){v.addEventListener('timeupdate',()=>{if(v===cur&&v.currentTime>=VOLTA-.3)vira();});v.addEventListener('ended',()=>{if(v===cur&&!trocando)vira();});}
  cam.toca=s=>{cam.parado=!s;if(s)cur.play().catch(()=>{});else{a.pause();b.pause();}};cam.atual=()=>cur;return cam;}
let pend=null;
async function fundo(bx,o,av={}){const res0=o.res==='tela'||!o.res?telaRes():+o.res;
  if(pend&&pend.eu===vez&&pend.bx===bx&&pend.ch===['v12',o.efeito||'agua',RES[res0][0],+o.fps||30].join('|')){pend.cor=o.cor;const x=[...bx.children].find(x=>x.viva),y=bx.lastChild;if(x)x.viva.cor(o.cor);else if(y&&y.pinta)y.pinta(o.cor);return;}   /* só mudou a cor no meio da geração: ela continua */
  const eu=++vez,vale=()=>eu===vez&&bx.isConnected,{cor,efeito='agua'}=o,est=e=>{if(vale()&&av.estado)av.estado(e);};
  bx.style.isolation='isolate';
  if(efeito==='original'){const cam=document.createElement('div'),v=novoV(AQUI+'ondas.mp4',true);v.style.filter='saturate(1.001)';cam.append(v);if(cor!=='#2f83b5')cam.insertAdjacentHTML('beforeend',`<div style="position:absolute;inset:0;background:${cor};mix-blend-mode:color"></div>`);cam.style.isolation='isolate';
    cam.toca=s=>s?v.play().catch(()=>{}):v.pause();v.play().catch(()=>{});await quadro(v);if(vale()){entra(bx,cam);est(null);}return;}
  const fps=+o.fps||30,[w,h]=RES[res0],ch=['v12',efeito,w,fps].join('|');
  const ja=bx.lastChild;if(ja&&ja.ch===ch&&ja.pinta){ja.pinta(cor);return;}
  const eup=pend={eu,bx,ch,cor};
  const pronto=async(b,src,mb,img)=>{const cam=dupla(src||URL.createObjectURL(b),eup.cor),v=cam.atual();cam.ch=ch;cam.ef=efeito;
    if(img&&!bx.children.length){cam.lastChild.style.background=`url(${AQUI+img}) center/cover`;cam.style.cssText+=';position:absolute;inset:0';bx.append(cam);v.play().catch(()=>{});pend=null;est({mb,ch});return;}   /* abrindo o app: o primeiro quadro aparece na hora, e o vídeo segue dele */
   v.play().catch(()=>{});await quadro(v);if(vale()){if(cam.pinta)cam.pinta(eup.cor,0);const y=bx.lastChild;entra(bx,cam,y&&y.ef===efeito?1800:700);est({mb:mb||b.size/1e6,ch});}if(pend===eup)pend=null;};
  if(PRONTOS[ch]){pronto(null,AQUI+PRONTOS[ch][0],PRONTOS[ch][1],PRONTOS[ch][2]);return;}
  const g=await op('readonly',s=>s.get(ch));if(!vale())return;if(g&&g.blob){pronto(g.blob);return;}
  /* ainda não tem essa qualidade: a Água toca já no vídeo que vem com o app; os outros efeitos aparecem ao vivo */
  if(efeito==='agua'&&(PRONTOS[PADRAO]||(bx.lastChild&&bx.lastChild.ef==='agua'&&bx.lastChild.pinta))){const y=bx.lastChild;if(y&&y.ef==='agua'&&y.pinta)y.pinta(cor);else{const [arq,,img]=PRONTOS[PADRAO],cam=dupla(AQUI+arq,cor),v=cam.atual();cam.ef='agua';cam.ch=PADRAO;v.play().catch(()=>{});
      if(!bx.children.length){cam.lastChild.style.background=`url(${AQUI+img}) center/cover`;cam.style.cssText+=';position:absolute;inset:0';bx.append(cam);}else{await quadro(v);if(!vale())return;entra(bx,cam);}est({p:0});}}
  else{const viva=[...bx.children].find(x=>x.viva&&x===bx.lastChild);
    if(viva){viva.viva.cor(cor);viva.viva.modo(efeito);}else{const cv=document.createElement('canvas');cv.style.cssText='width:100%;height:100%;object-fit:cover';entra(bx,cv);cv.viva=liga(cv,cor,efeito);}}
  await new Promise(r=>setTimeout(r,900));if(!vale())return;                       /* espera a pessoa parar de mexer na cor */
  const t0=performance.now(),b=await grava({modo:efeito,w,h,fps},p=>est({p}),vale);if(!b){if(pend===eup)pend=null;est({falhou:true});return;}
  EST[ch]=(performance.now()-t0)/1000;await guarda(ch,b);if(vale())pronto(b);}
/* o que foi escolhido (Configurações ou tela de comparar) */
const PAD={midia:'ondas',cor:'#8b919c',efeito:'agua',fps:30,res:'tela',pel:0,pai:60};
const lido=()=>{try{return {...PAD,...JSON.parse(localStorage.getItem('fluxo-fundo2')||'{}')};}catch(e){return {...PAD};}};
const salva=o=>{try{localStorage.setItem('fluxo-fundo2',JSON.stringify({...lido(),...o}));}catch(e){}};
const para=()=>{vez++;};
return {claro:v=>{CLARO=!!v;},minis,motor,matriz,liga,para,fundo,grava,tons,MODOS,RES,EST,telaRes,telaHz,opFps,lido,salva,PAD,VOLTA};})();
