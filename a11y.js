/* Accessibility helpers shared by every page: table scroll boxes and skip-link focus. */
(function(){
  function wrapTables(root){
    (root||document).querySelectorAll('table').forEach(function(t){
      var p=t.parentElement;
      if(!p||p.classList.contains('a11y-scroll')||t.closest('details.a11y-data'))return;
      var cs=getComputedStyle(p);
      if(cs.overflowX==='auto'||cs.overflowX==='scroll')return;
      var box=document.createElement('div');
      box.className='a11y-scroll';
      box.setAttribute('tabindex','0');
      box.setAttribute('role','region');
      var h=t.querySelector('caption');
      var lab=h?h.textContent:'';
      if(!lab){var prev=t.previousElementSibling;while(prev&&!/^H[1-4]$/.test(prev.tagName))prev=prev.previousElementSibling;if(prev)lab=prev.textContent;}
      box.setAttribute('aria-label',(lab?lab.trim()+' – ':'')+'table, scrolls sideways');
      p.insertBefore(box,t);box.appendChild(t);
    });
  }
  function labelControls(){
    document.querySelectorAll('select,input:not([type=hidden])').forEach(function(el){
      if(el.getAttribute('aria-label')||el.labels&&el.labels.length)return;
      var n=el.previousSibling,txt='';
      while(n&&!txt){if(n.nodeType===3)txt=n.textContent.trim();else if(n.nodeType===1&&n.tagName!=='SELECT'&&n.tagName!=='INPUT')txt=n.textContent.trim();else break;n=n.previousSibling;}
      txt=txt.replace(/[:\s]+$/,'');
      if(!txt&&el.placeholder)txt='Search, for example '+el.placeholder.replace(/^e\.g\.\s*/,'');
      if(txt)el.setAttribute('aria-label',txt);
    });
  }
  function init(){
    wrapTables();
    labelControls();
    var m=document.getElementById('main');
    document.querySelectorAll('a.skip-link').forEach(function(a){a.addEventListener('click',function(){if(m){m.setAttribute('tabindex','-1');m.focus();}});});
    // Tables drawn later by filters get the same treatment
    if(window.MutationObserver){var t;new MutationObserver(function(){clearTimeout(t);t=setTimeout(wrapTables,150);}).observe(document.body,{childList:true,subtree:true});}
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();
