#!/usr/bin/env python3
"""GitHub Actions step: parts/ から 公開する ファイル（dist/）を つくる。
新しい v1.00（12/29〜・目次 v2）: parts/index.html.sha256 の「#yk v=2」と 行（sha256  index.html.partNNN  バイト数  役わり[  admin]）。
  ① 目次に ある ファイルが ぜんぶ あって、大きさ・SHA-256・暗号の 目印（番号・鍵の 確認）が あうか
  ② dist/index.html ＝ ローダー（合言葉・招待リンクで 鍵を えて、ブラウザで とく。検索よけ noindex つき）
  ③ dist/parts/ ＝ 目次に ある 暗号の ファイルと index.html.sha256（目次に ない ファイルは 公開しない）
  v1.19〜: 原画（役わり src:）は 公開しない（GitHub Pages の 公開サイトは 1GB まで）。parts/ には のこり、
  ゲームは 管理者モードで 要る とき だけ raw.githubusercontent.com から 読む。
1つでも あわなければ とまる（いま 公開中の サイトは そのまま）。
"""
from pathlib import Path
import hashlib
import re
import shutil
import sys


LOADER = r'''<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex,nofollow,noarchive">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="theme-color" content="#f6efe2">
<title>やっこの冒険</title>
<style>
html,body{margin:0;height:100%;background:#f6efe2;color:#5a3a2e;font-family:"Hiragino Maru Gothic ProN","Hiragino Sans","Yu Gothic","Noto Sans JP",sans-serif}
#ykBox{position:fixed;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:24px;box-sizing:border-box;text-align:center;gap:14px}
#ykMsg{font-size:20px;line-height:1.6;max-width:340px;white-space:pre-line}
#ykForm{display:none;flex-direction:column;gap:10px;width:min(320px,100%)}
#ykPass{font-size:22px;padding:10px 12px;border:2px solid #c9a24a;border-radius:12px;background:#fffaf0;color:#5a3a2e;text-align:center}
.ykBtn{font-size:20px;padding:10px 16px;border:0;border-radius:14px;background:#8e2f45;color:#fff;font-weight:bold}
#ykBar{width:min(280px,80%);height:12px;border-radius:6px;background:#f3e6cc;overflow:hidden;display:none}
#ykBar>div{height:100%;width:0;background:#c9a24a}
#ykRe{display:none}
.ykSub{background:#fffaf0;color:#8e2f45;border:2px solid #c9a24a}
#ykAsk{display:none;flex-direction:column;gap:10px;width:min(320px,100%)}
</style>
</head>
<body>
<div id="ykBox"><div id="ykMsg">じゅんびしています…</div><div id="ykBar"><div></div></div>
<form id="ykForm" autocomplete="off"><input id="ykPass" type="text" inputmode="text" autocapitalize="off" autocorrect="off" spellcheck="false" placeholder="合言葉"><button class="ykBtn" type="submit">ひらく</button></form>
<div id="ykAsk"><button class="ykBtn" id="ykGo" type="button">ダウンロードする</button><button class="ykBtn ykSub" id="ykNo" type="button">やめる</button></div>
<button class="ykBtn" id="ykRe" type="button" onclick="location.reload()">ひらきなおす</button></div>
<script>
/* やっこの冒険 ローダー（v0.43〜）。ゲームの 中身（プログラム・絵）は parts/ に 暗号で 置いてあり、ここで とく。
   鍵: 招待リンク（#k=…）→ この端末に おぼえる。おぼえていなければ 合言葉を きく。
   12/28〜: 一度 ダウンロードした パーツは この端末（Cache API「yakko-parts-v1」・名前に SHA）に 保存する。
   12/29〜（新しい v1.00・目次 v2）: 目次の 行の 順に つなぐ。役わりごとの ファイル（番号は 役わりに ついて 変わらない）。
   「admin」の 行（原画）は ダウンロード しない（ゲームが 管理者モードで 必要な とき だけ よむ）。
   ひらく たびに サイトの 一覧と くらべ、足りない 分が あれば 大きさを 出して「本当に ダウンロードしますか？」と きく
   （iPhone の Safari では Wi-Fi か どうかは わからない。12/28 ユーザー「良い案だと思います。進めましょう。」）。 */
/* やっこの冒険 v0.43〜 パーツの 暗号（ブラウザ・node 共通。tools/yk_crypt.py と 同じ 形・同じ バイト）。
   ローダー（scripts/assemble.py の LOADER）と ゲーム本体（my_v043_enc.js）に そのまま 入る。名前は YKC だけ。 */
var YKC=(()=>{const S=(globalThis.crypto||{}).subtle,TE=new TextEncoder(),REC=1048576,HDR=32,MAGIC=[89,75,69,49];
  const hex=b=>Array.from(b,v=>v.toString(16).padStart(2,'0')).join(''),unhex=h=>Uint8Array.from((h.match(/../g)||[]).map(x=>parseInt(x,16)));
  const b64u=b=>{let s='';for(let i=0;i<b.length;i+=32768)s+=String.fromCharCode.apply(null,b.subarray(i,i+32768));return btoa(s).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');};
  const unb64u=t=>{const s=atob(String(t).replace(/-/g,'+').replace(/_/g,'/')+'='.repeat((4-String(t).length%4)%4));return Uint8Array.from(s,c=>c.charCodeAt(0));};
  const cat=a=>{let n=0;for(const x of a)n+=x.length;const o=new Uint8Array(n);let p=0;for(const x of a){o.set(x,p);p+=x.length;}return o;};
  const u32=v=>new Uint8Array([v>>>24&255,v>>>16&255,v>>>8&255,v&255]);
  async function hk(base,info,bits){return new Uint8Array(await S.deriveBits({name:'HKDF',hash:'SHA-256',salt:new Uint8Array(0),info:TE.encode(info)},base,bits));}
  async function keys(K){if(!(K instanceof Uint8Array)||K.length!==32)throw new Error('key');const base=await S.importKey('raw',K,'HKDF',false,['deriveBits']);
    const e=await hk(base,'yakko-enc-v1',256),m=await hk(base,'yakko-iv-v1',256),kcv=await hk(base,'yakko-kcv-v1',64);
    return{K,kcv,kcvHex:hex(kcv),enc:await S.importKey('raw',e,'AES-GCM',false,['encrypt','decrypt']),mac:await S.importKey('raw',m,{name:'HMAC',hash:'SHA-256'},false,['sign'])};}
  function norm(p){return String(p||'').normalize('NFKC').replace(/[\s・･·\-‐－—_.,、。，．]+/g,'').replace(/[ァ-ヶ]/g,c=>String.fromCharCode(c.charCodeAt(0)-0x60));}
  async function kdf(pass,saltHex,iter){const base=await S.importKey('raw',TE.encode(norm(pass)),'PBKDF2',false,['deriveBits']);
    return new Uint8Array(await S.deriveBits({name:'PBKDF2',hash:'SHA-256',salt:cat([TE.encode('yakko-adventure-v1:'),unhex(saltHex)]),iterations:iter},base,256));}
  function header(k,nrec,plen,kcv){const h=new Uint8Array(HDR);h.set(MAGIC,0);h[4]=1;h[5]=0;h[6]=k>>8&255;h[7]=k&255;h.set(u32(nrec),8);h.set(u32(plen),12);h.set(kcv,16);return h;}
  const encSize=plen=>{const n=Math.max(1,Math.ceil(plen/REC));return HDR+plen+28*n;};
  async function encPart(ks,k,plain){const plen=plain.length,nrec=Math.max(1,Math.ceil(plen/REC)),h=header(k,nrec,plen,ks.kcv),h16=h.subarray(0,16),out=new Uint8Array(encSize(plen));out.set(h,0);let pos=HDR;
    for(let r=0;r<nrec;r++){const p=plain.subarray(r*REC,Math.min(plen,(r+1)*REC)),rb=u32(r);
      const iv=new Uint8Array(await S.sign('HMAC',ks.mac,cat([TE.encode('iv'),h16,rb,p]))).subarray(0,12);
      const ct=new Uint8Array(await S.encrypt({name:'AES-GCM',iv,additionalData:cat([h16,rb]),tagLength:128},ks.enc,p));out.set(iv,pos);out.set(ct,pos+12);pos+=12+ct.length;}
    if(pos!==out.length)throw new Error('enc size');return out;}
  function readHeader(d){if(d.length<HDR||d[0]!==89||d[1]!==75||d[2]!==69||d[3]!==49||d[4]!==1)throw new Error('暗号の パーツでは ありません');
    return{k:d[6]<<8|d[7],nrec:(d[8]<<24>>>0)+(d[9]<<16)+(d[10]<<8)+d[11],plen:(d[12]<<24>>>0)+(d[13]<<16)+(d[14]<<8)+d[15],kcvHex:hex(d.subarray(16,24)),h16:d.slice(0,16)};}
  /* records(r0,r1): その パーツの レコード r0〜r1-1 だけ（d は ヘッダ＋その レコードまでの バイトが あれば よい） */
  async function decPart(ks,k,d,r1){const H=readHeader(d);if(H.k!==k)throw new Error('パーツの 番号が ちがいます');if(H.kcvHex!==ks.kcvHex)throw new Error('合言葉（鍵）が ちがいます');
    const n=r1==null?H.nrec:Math.min(H.nrec,r1),out=[];let pos=HDR;
    for(let r=0;r<n;r++){const len=Math.min(REC,H.plen-r*REC),iv=d.subarray(pos,pos+12),ct=d.subarray(pos+12,pos+12+len+16);if(ct.length!==len+16)throw new Error('パーツが みじかすぎます');
      out.push(new Uint8Array(await S.decrypt({name:'AES-GCM',iv,additionalData:cat([H.h16,u32(r)]),tagLength:128},ks.enc,ct)));pos+=12+len+16;}
    if(r1==null&&pos!==d.length)throw new Error('パーツの 大きさが ちがいます');return out.length===1?out[0]:cat(out);}
  async function sha256(b){return hex(new Uint8Array(await S.digest('SHA-256',b)));}
  async function gitSha(b){return hex(new Uint8Array(await S.digest('SHA-1',cat([TE.encode('blob '+b.length+'\0'),b]))));}
  function parseSha(t){const L=String(t||'').split('\n').map(s=>s.trim()).filter(Boolean),meta={},parts=[];if(!L.length)return null;
    for(const l of L.slice(1)){if(l.startsWith('#yk')){for(const x of l.split(/\s+/).slice(1)){const i=x.indexOf('=');if(i>0)meta[x.slice(0,i)]=x.slice(i+1);}}else{const m=/^([0-9a-f]{64})\s+(index\.html\.part\d{3})$/.exec(l);if(m)parts.push({name:m[2],sha:m[1]});}}
    return{plain:L[0].split(/\s+/)[0],parts,meta,enc:!!meta.v};}
  function shaText(plain,encShas,m){return[`${plain}  index.html`,...encShas.map((s,i)=>`${s}  index.html.part${String(i+1).padStart(3,'0')}`),`#yk v=1 ver=${m.ver} kcv=${m.kcv} salt=${m.salt} iter=${m.iter}`].join('\n')+'\n';}
  return{REC,HDR,hex,unhex,b64u,unb64u,cat,keys,kdf,norm,encPart,decPart,readHeader,encSize,sha256,gitSha,parseSha,shaText};})();
(()=>{const LS='yakko-key-v1',$=id=>document.getElementById(id),sleep=ms=>new Promise(r=>setTimeout(r,ms));
  const say=(t,mode)=>{$('ykMsg').textContent=t;$('ykForm').style.display=mode==='ask'?'flex':'none';$('ykBar').style.display=mode==='bar'?'block':'none';$('ykRe').style.display=mode==='re'?'inline-block':'none';$('ykAsk').style.display=mode==='dl'?'flex':'none';};
  const CN='yakko-parts-v1',ck=p=>new Request('parts/'+p.name+'?s='+p.sha);let C=null,store=false;
  /* 目次 v2: 「#yk v=2 …」と「sha256  index.html.partNNN  バイト数  役わり[  admin]」。parts＝ページに つなぐ もの（admin で ない）・all＝ぜんぶ */
  function man2(t){const m=/^#yk (.*)$/m.exec(t||'');if(!m)return null;const M={};m[1].trim().split(/\s+/).forEach(kv=>{const i=kv.indexOf('=');if(i>0)M[kv.slice(0,i)]=kv.slice(i+1);});if(M.v!=='2')return null;
    const all=[];for(const l of String(t).split('\n')){if(!l.trim()||l[0]==='#')continue;const c=l.trim().split(/\s+/),n=/^index\.html\.part(\d{3,})$/.exec(c[1]||'');
      if(!n||!/^[0-9a-f]{64}$/.test(c[0])||!(+c[2]>0))return null;all.push({sha:c[0],name:c[1],n:+n[1],size:+c[2],role:c[3],admin:c[4]==='admin'});}
    const parts=all.filter(p=>!p.admin);return parts.length?{meta:M,all,parts}:null;}
  const confirmDl=bytes=>new Promise(res=>{say('','dl');const mb=Math.max(1,Math.round(bytes/1e6));
    $('ykMsg').innerHTML='ダウンロードが 必要です<br><b>約 '+mb+'MB</b><br>本当に ダウンロードしますか？';
    $('ykGo').onclick=()=>{$('ykGo').onclick=$('ykNo').onclick=null;res(true);};$('ykNo').onclick=()=>{$('ykGo').onclick=$('ykNo').onclick=null;res(false);};});
  const bar=f=>{$('ykBar').firstChild.style.width=Math.round(Math.max(0,Math.min(1,f))*100)+'%';};
  const ask=msg=>new Promise(res=>{say(msg,'ask');const f=$('ykForm'),i=$('ykPass');i.value='';setTimeout(()=>{try{i.focus();}catch(e){}},50);
    f.onsubmit=e=>{e.preventDefault();const v=i.value;if(!YKC.norm(v))return;f.onsubmit=null;try{i.blur();}catch(e2){}res(v);};});
  async function manifest(){for(let t=0;t<4;t++){try{const r=await fetch('parts/index.html.sha256',{cache:t?'reload':'no-cache'});if(r.ok){const m=man2(await r.text());if(m)return m;}}catch(e){}await sleep(800*(t+1));}return null;}
  async function getPart(p,onp){
    if(C){try{const r=await C.match(ck(p));if(r){const b=new Uint8Array(await r.arrayBuffer());if(await YKC.sha256(b)===p.sha)return b;await C.delete(ck(p));}}catch(e){}}
    for(let t=0;t<4;t++){try{const r=await fetch('parts/'+p.name,{cache:store?'no-store':(t?'reload':'no-cache')});if(!r.ok)throw new Error(r.status);
        let b;if(onp&&r.body){const rd=r.body.getReader(),ch=[];let n=0;for(;;){const{done,value}=await rd.read();if(done)break;ch.push(value);n+=value.length;onp(n);}b=YKC.cat(ch);}
        else b=new Uint8Array(await r.arrayBuffer());
        if(await YKC.sha256(b)!==p.sha)throw new Error('sha');
        if(C&&store){try{await C.put(ck(p),new Response(b,{headers:{'content-type':'application/octet-stream'}}));}catch(e){store=false;}}return b;}catch(e){await sleep(800*(t+1));}}throw new Error('net');}
  async function main(){if(!(globalThis.crypto&&crypto.subtle)){say('この ブラウザでは ひらけません（Safari で ひらいてください）','re');return;}
    const man=await manifest();if(!man){say('ゲームを よみこめませんでした。少し まってから ひらきなおしてください。','re');return;}
    let ks=null,saved=false;const m=/[#&]k=([A-Za-z0-9_-]{43})(?![A-Za-z0-9_-])/.exec(location.hash);
    try{if(m)ks=await YKC.keys(YKC.unb64u(m[1]));}catch(e){ks=null;}
    if(ks&&ks.kcvHex!==man.meta.kcv)ks=null;
    if(!ks){try{const s=localStorage.getItem(LS);if(s){const t=await YKC.keys(YKC.unb64u(s));if(t.kcvHex===man.meta.kcv)ks=t;else saved=true;}}catch(e){}}
    let msg=saved?'合言葉が かわりました。新しい 合言葉を いれてください':m?'この 招待リンクは つかえません。合言葉を いれてください':'合言葉を いれてください';
    while(!ks){const p=await ask(msg);say('たしかめています…');try{const t=await YKC.keys(await YKC.kdf(p,man.meta.salt,+man.meta.iter||310000));if(t.kcvHex===man.meta.kcv){ks=t;break;}}catch(e){}msg='合言葉が ちがいます。もう一度 いれてください';}
    try{localStorage.setItem(LS,YKC.b64u(ks.K));}catch(e){}
    try{if(globalThis.caches)C=await caches.open(CN);}catch(e){C=null;}
    /* 前の 版の パーツは 先に けす（もう つかえない。のこすと 空きが 足りず 新しい パーツを 保存できない） */
    const want=new Set(man.all.map(p=>ck(p).url));
    if(C){try{for(const r of await C.keys())if(!want.has(r.url))await C.delete(r);}catch(e){}}
    /* 保存できない（Cache API が ない・空きが 足りない。プライベートブラウズ など）ときは 保存せず、毎回 ぜんぶの 大きさで きく */
    const miss=[];for(const p of man.parts){let h=null;if(C){try{h=await C.match(ck(p));}catch(e){}}if(!h)miss.push(p);}
    if(miss.length){say('たしかめています…');const bytes=miss.reduce((a,p)=>a+p.size,0);
      if(C){try{const e=navigator.storage&&navigator.storage.estimate?await navigator.storage.estimate():null;store=!e||!e.quota||e.quota-(e.usage||0)>bytes*1.2;}catch(e){store=true;}}
      const ok=await confirmDl(bytes);
      if(!ok){say('ダウンロードを やめました。\nWi-Fi の ある ところで\nもう一度 ひらいてください','re');return;}}
    /* ％（0〜90。90〜100 は ゲームの 本体）: 分母は 開く 前に わかる「ダウンロードする 量」と「読みこむ 量」（目次の バイト数）。
       ダウンロードは 1MB あたりの 時間が 長いので、この 端末で 前に かかった 速さ（yk-speed-v1）で 重みを つける（はじめては 決めた 値）。
       ゲームの ページを 開いたら ページの はじめの ％（文字の 量で 見つもる __lp）を 止めて、ここから 同じ 形（「よみこんでいます ○%」）で 出す。
       ユーザー（12/30）「そもそもダウンロードするファイル容量である分母が毎回わかるなら、パーセンテージも正しくわかるのでは？」 */
    const SPK='yk-speed-v1';let sp={};try{sp=JSON.parse(localStorage.getItem(SPK)||'{}')||{};}catch(e){sp={};}
    const vD=sp.d>0?sp.d:4e6,vR=sp.r>0?sp.r:25e6,N=man.parts.length,isMiss=new Set(miss.map(p=>p.name));
    const D=miss.reduce((a,p)=>a+p.size,0),R=man.parts.reduce((a,p)=>a+p.size,0),W=D/vD+R/vR,got=new Map();let readB=0,shown=0,opened=false;
    const ui=force=>{if(window.__go)return;let g=0;for(const v of got.values())g+=v;const p=Math.max(0,Math.min(90,Math.floor(90*(g/vD+readB/vR)/W)));if(p<=shown&&!force)return;shown=Math.max(shown,p);
      if(opened){const m=document.getElementById('loadMsg'),b=document.getElementById('loadBar');if(m&&b&&b.firstChild)m.textContent='よみこんでいます '+(b.firstChild.style.width=shown+'%');}else bar(shown/100);};
    const onp=p=>isMiss.has(p.name)?(n=>{got.set(p.name,Math.min(n,p.size));ui();}):null;
    say('よみこんでいます','bar');bar(0);const dec=new TextDecoder('utf-8'),t0=performance.now();let t1=0,next=getPart(man.parts[0],onp(man.parts[0]));
    for(let i=0;i<N;i++){let b;try{b=await next;}catch(e){if(!opened){say('通信が うまく いきません。ひらきなおしてください。','re');return;}alert('通信が とぎれました。ゲームを ひらきなおしてください。');location.reload();return;}
      const pi=man.parts[i];if(isMiss.has(pi.name))got.set(pi.name,pi.size);
      if(i+1<N)next=getPart(man.parts[i+1],onp(man.parts[i+1]));let plain;try{plain=await YKC.decPart(ks,pi.n,b);}catch(e){if(!opened){say('ゲームの ファイルを ひらけません（'+e.message+'）。','re');return;}alert('ゲームの ファイルを ひらけません。ひらきなおしてください。');location.reload();return;}
      b=null;const t=dec.decode(plain,{stream:i+1<N});plain=null;if(i+1===N)t1=performance.now();
      if(!opened){document.open();opened=true;}document.write(t);if(i===0){try{clearInterval(window.__lp);}catch(e){}ui(true);}
      readB+=pi.size;ui();await sleep(0);}
    document.close();
    /* 速さを おぼえる（つぎの ％の 重み）。さいごの パーツ（ゲームの 本体）を 書く 前までの 時間で はかる */
    try{const T=(t1-t0)/1000,R1=R-man.parts[N-1].size,mix=(o,v)=>o>0?(o+v)/2:v;
      if(T>0.5&&R1>0){if(!D)sp.r=mix(sp.r,R1/T);else sp.d=mix(sp.d,D/Math.max(T*0.2,T-R1/vR));localStorage.setItem(SPK,JSON.stringify({d:sp.d||undefined,r:sp.r||undefined}));}}catch(e){}
    /* 今の 一覧に ない（前の 版の）パーツは けす。この 保存を けさないで ほしいと たのむ（Safari は ことわる ことも ある） */
    if(C){try{for(const r of await C.keys())if(!want.has(r.url))await C.delete(r);}catch(e){}try{if(navigator.storage&&navigator.storage.persist)await navigator.storage.persist();}catch(e){}}}
  main().catch(e=>{try{say('ひらけませんでした（'+(e&&e.message||e)+'）','re');}catch(e2){}});})();
</script>
</body>
</html>
'''

src = Path('parts')
sha_file = src / 'index.html.sha256'
if not sha_file.exists():
    sys.exit('ERROR: parts/index.html.sha256 missing')
lines = [l.strip() for l in sha_file.read_text(encoding='ascii').splitlines() if l.strip()]
meta = {}
for l in lines:
    if l.startswith('#yk'):
        meta = dict(x.split('=', 1) for x in l.split()[1:] if '=' in x)
if meta.get('v') != '2':
    sys.exit('ERROR: index.html.sha256 is not version 2 (#yk v=2)')
want = []
for l in lines:
    if l.startswith('#'):
        continue
    m = re.fullmatch(r'([0-9a-f]{64})\s+(index\.html\.part(\d{3,}))\s+(\d+)\s+(\S+)(\s+admin)?', l)
    if not m:
        sys.exit(f'ERROR: bad line in index.html.sha256: {l}')
    want.append((m.group(2), m.group(1), int(m.group(3)), int(m.group(4)), m.group(5), bool(m.group(6))))
if not want:
    sys.exit('ERROR: no files listed in index.html.sha256')
if len({w[0] for w in want}) != len(want):
    sys.exit('ERROR: a file is listed twice in index.html.sha256')
for name, sha, n, size, role, admin in want:
    p = src / name
    if not p.exists():
        sys.exit(f'ERROR: {name} is listed in index.html.sha256 but missing in parts/')
    b = p.read_bytes()
    if len(b) != size:
        sys.exit(f'ERROR: size mismatch: {name} ({len(b)} != {size})')
    if hashlib.sha256(b).hexdigest() != sha:
        sys.exit(f'ERROR: sha256 mismatch: {name}')
    if b[:5] != b'YKE1\x01' or int.from_bytes(b[6:8], 'big') != n or b[16:24].hex() != meta.get('kcv'):
        sys.exit(f'ERROR: {name} is not an encrypted part of this set')
out = Path('dist')
out.mkdir(exist_ok=True)
(out / 'parts').mkdir(exist_ok=True)
pub = [w for w in want if not w[4].startswith('src:')]
for name, *_ in pub:
    shutil.copyfile(src / name, out / 'parts' / name)
shutil.copyfile(sha_file, out / 'parts' / 'index.html.sha256')
(out / 'index.html').write_text(LOADER, encoding='utf-8')
listed = {w[0] for w in want}
extra = sorted(p.name for p in src.glob('index.html.part*') if p.name not in listed)
for name, sha, n, size, role, admin in want:
    print(f"{name}: {size} bytes {role}{' admin' if admin else ''}")
if extra:
    print('NOTE: not listed (not published): ' + ' '.join(extra))
print('NOTE: src (not published, read from raw.githubusercontent.com): ' + ' '.join(w[0] for w in want if w[4].startswith('src:')))
pub_bytes = sum(w[3] for w in pub) + sha_file.stat().st_size + len(LOADER.encode('utf-8'))
print(f'published bytes: {pub_bytes}')
if pub_bytes > 1000000000:
    sys.exit(f'ERROR: published site is larger than 1 GB ({pub_bytes} bytes)')
print(f"OK: dist/index.html (loader) + {len(pub)} encrypted files published ({sum(1 for w in pub if w[5])} admin; {len(want)-len(pub)} src kept in parts/), version {meta.get('ver')}")
