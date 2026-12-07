(function(){
  var $  = function(s,r){return (r||document).querySelector(s);};
  var $$ = function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s));};
  var LS = 'xhs-guide-v2-';
  function lsKey(k){return LS+k;}
  function safeGet(k){try{return localStorage.getItem(lsKey(k));}catch(e){return null;}}
  function safeSet(k,v){try{localStorage.setItem(lsKey(k),v);}catch(e){}}

  /* 主题 */
  var tp=$('.theme-picker');
  if(tp){
    $('.tp-trigger',tp).addEventListener('click',function(){tp.dataset.open=tp.dataset.open==='1'?'0':'1';});
    var saved=safeGet('theme'); if(saved) document.body.dataset.theme=saved;
    $$('[data-theme]',tp).forEach(function(b){
      b.addEventListener('click',function(){
        document.body.dataset.theme=b.dataset.theme;
        safeSet('theme',b.dataset.theme);
        $$('[data-theme]',tp).forEach(function(x){x.setAttribute('aria-current',String(x===b));});
        tp.dataset.open='0';
      });
    });
    document.addEventListener('click',function(e){if(!tp.contains(e.target)) tp.dataset.open='0';});
  }

  /* 已读进度（localStorage 持久化） */
  var read={};
  try{read=JSON.parse(safeGet('read')||'{}')||{};}catch(e){read={};}
  function refreshProgress(){
    var n=Object.keys(read).length;
    var p=$('.toc-progress'); if(p) p.textContent='已读 '+n+'/7';
    var c=$('.ch-ctxbar .cx-progress'); if(c) c.textContent='已读 '+n+'/7';
    $$('.toc-row').forEach(function(r){r.classList.toggle('read',!!read[r.dataset.ch]);});
  }
  function markRead(n){ if(read[n])return; read[n]=1; safeSet('read',JSON.stringify(read)); refreshProgress(); }

  /* 章节开合 */
  function setChapter(n,on){
    var ch=document.getElementById('ch-'+n);
    var row=$('.toc-row[data-ch="'+n+'"]');
    var tab=$('#doc-tabs .tab[data-ch="'+n+'"]');
    if(!ch)return;
    ch.classList.toggle('open',!!on);
    if(row) row.classList.toggle('open',!!on);
    if(tab) tab.classList.toggle('on',!!on);
  }
  function openChapter(n,scroll){
    setChapter(n,true);
    var ch=document.getElementById('ch-'+n);
    if(scroll&&ch){ch.scrollIntoView({behavior:'smooth',block:'start'});ch.classList.add('flash');setTimeout(function(){ch.classList.remove('flash');},1400);}
  }
  function currentOpen(){
    var o=$$('.bd-chapter.open');
    return o.length?o[o.length-1].id.replace('ch-',''):'1';
  }

  /* tab 点击：展开对应章并滚动 */
  $$('#doc-tabs .tab').forEach(function(t){
    t.addEventListener('click',function(){openChapter(t.dataset.ch,true);});
  });

  /* 目录行点击：手风琴开合 */
  $$('.toc-row').forEach(function(row){
    row.addEventListener('click',function(){
      var n=row.dataset.ch;
      var ch=document.getElementById('ch-'+n);
      var willOpen=!(ch&&ch.classList.contains('open'));
      setChapter(n,willOpen);
      if(willOpen&&ch) ch.scrollIntoView({behavior:'smooth',block:'start'});
    });
  });

  /* 全部展开 / 收起 */
  var exp=$('.toc-expand');
  if(exp) exp.addEventListener('click',function(){
    var chs=$$('.bd-chapter');
    var anyClosed=chs.some(function(c){return !c.classList.contains('open');});
    chs.forEach(function(c){setChapter(c.id.replace('ch-',''),anyClosed);});
    exp.textContent=anyClosed?'全部收起':'全部展开';
  });

  /* 章内动作 */
  $$('.bd-chapter').forEach(function(ch){
    ch.addEventListener('click',function(e){
      var col=e.target.closest('[data-collapse]');
      var totoc=e.target.closest('[data-totoc]');
      var next=e.target.closest('[data-next]');
      if(col){setChapter(col.dataset.collapse,false);}
      else if(totoc){var t=$('.chapter-toc');if(t)t.scrollIntoView({behavior:'smooth',block:'start'});}
      else if(next){var cur=next.dataset.next;setChapter(cur,false);openChapter(String(Number(cur)+1),true);}
    });
  });

  /* 读到章尾计入已读 */
  if('IntersectionObserver' in window){
    var endOb=new IntersectionObserver(function(es){
      es.forEach(function(e){if(e.isIntersecting){var ch=e.target.closest('.bd-chapter');if(ch)markRead(ch.id.replace('ch-',''));}});
    },{rootMargin:'0px 0px -6% 0px',threshold:0});
    $$('.bd-chapter .ch-actions').forEach(function(a){endOb.observe(a);});

    /* 阅读中上下文条 */
    var bar=$('.ch-ctxbar');
    var inView=new Map();
    var paint=function(){
      var pick=null,top=Infinity;
      inView.forEach(function(vis,ch){if(vis){var y=ch.getBoundingClientRect().top;if(y<top){top=y;pick=ch;}}});
      if(pick){
        var cc=$('.cx-ch'); if(cc) cc.textContent='第 '+pick.id.replace('ch-','')+' 章';
        bar.classList.add('show');
      }else{bar.classList.remove('show');}
    };
    var bodyOb=new IntersectionObserver(function(es){
      es.forEach(function(e){inView.set(e.target,e.isIntersecting);});paint();
    },{threshold:0,rootMargin:'-100px 0px -38% 0px'});
    $$('.bd-chapter').forEach(function(c){bodyOb.observe(c);});
    var back=$('.cx-totoc'); if(back) back.addEventListener('click',function(){var t=$('.chapter-toc');if(t)t.scrollIntoView({behavior:'smooth',block:'start'});});
  }

  /* 图片灯箱 */
  var lb=document.getElementById('lightbox');
  if(lb){
    document.addEventListener('click',function(e){
      var im=e.target.closest('img[data-zoom]');
      if(im){$('#lb-img',lb).src=im.src;lb.classList.add('on');}
    });
    $('.lb-close',lb).addEventListener('click',function(){lb.classList.remove('on');});
    lb.addEventListener('click',function(e){if(e.target===lb)lb.classList.remove('on');});
    document.addEventListener('keydown',function(e){if(e.key==='Escape')lb.classList.remove('on');});
  }

  refreshProgress();
  setChapter(currentOpen(),true);
})();