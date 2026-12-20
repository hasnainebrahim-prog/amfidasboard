/* Gives every Chart.js chart a text description for screen readers and a
   "Show the numbers" table under it, kept in step when filters redraw the chart. */
(function(){
  if(!window.Chart)return;
  if(window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches){Chart.defaults.animation=false;}
  function fmt(v){
    if(v==null||v===''||(typeof v==='number'&&isNaN(v)))return '–';
    if(typeof v==='object'){
      if('y' in v&&'x' in v)return fmt(v.x)+', '+fmt(v.y);
      if('y' in v)return fmt(v.y);
      return String(v);
    }
    if(typeof v==='number')return v.toLocaleString('en-IN',{maximumFractionDigits:2});
    return String(v);
  }
  function titleOf(chart){
    var t=chart.options&&chart.options.plugins&&chart.options.plugins.title&&chart.options.plugins.title.text;
    if(Array.isArray(t))t=t.join(' ');
    if(t)return String(t);
    var el=chart.canvas,n=el;
    while(n&&n!==document.body){var p=n.previousElementSibling;while(p){if(/^H[2-4]$/.test(p.tagName))return p.textContent.trim();p=p.previousElementSibling;}n=n.parentElement;}
    return 'Chart';
  }
  function fmtFor(chart,d){
    try{
      var horiz=chart.options&&chart.options.indexAxis==='y';
      var id=horiz?(d.xAxisID||'x'):(d.yAxisID||'y');
      var sc=chart.scales&&chart.scales[id];
      var cb=sc&&sc.options&&sc.options.ticks&&sc.options.ticks.callback;
      if(cb&&!(Chart.Ticks&&cb===Chart.Ticks.formatters.numeric)){
        return function(v){
          if(v==null||(typeof v==='object'&&v!==null))return fmt(v);
          var out=cb.call(sc,v,0,[{value:v}]);
          return (out==null||out==='')?fmt(v):String(out);
        };
      }
    }catch(e){}
    return fmt;
  }
  function describe(chart){
    var cv=chart.canvas;if(!cv)return;
    var data=chart.data||{},labels=(data.labels||[]).slice(),sets=(data.datasets||[]).filter(function(d){return !d.hidden;});
    var title=titleOf(chart);
    var names=sets.map(function(d,i){return d.label||('Series '+(i+1));});
    var F=sets.map(function(d){return fmtFor(chart,d);});
    var type=(chart.config&&chart.config.type)||'';
    var kind={bar:'Bar chart',line:'Line chart',pie:'Pie chart',doughnut:'Doughnut chart',scatter:'Dot chart',bubble:'Bubble chart',radar:'Radar chart'}[type]||'Chart';
    var timeLike=labels.length>1&&labels.every(function(l){return /(19|20)\d{2}|^[A-Z][a-z]{2}-\d{2}$|Q\/E|FY/.test(String(l));});
    var span='',last='';
    if(labels.length&&sets.length){
      if(timeLike){
        var li=labels.length-1;
        span=' from '+labels[0]+' to '+labels[li];
        last=' Latest ('+labels[li]+'): '+sets.slice(0,4).map(function(d,i){return names[i]+' '+F[i](d.data[li]);}).join('; ')+'.';
      }else{
        span=' across '+labels.length+' items';
        var d0=sets[0].data||[],bi=0;
        for(var i=1;i<d0.length;i++){var a=typeof d0[i]==='number'?d0[i]:NaN,b=typeof d0[bi]==='number'?d0[bi]:NaN;if(!isNaN(a)&&(isNaN(b)||a>b))bi=i;}
        last=' Highest '+names[0]+': '+labels[bi]+' at '+F[0](d0[bi])+'.';
      }
    }
    var label=title+'. '+kind+(names.length?' of '+names.join(', '):'')+span+'.'+last+' The full numbers are in the table below the chart.';
    cv.setAttribute('role','img');
    cv.setAttribute('aria-label',label);
    var box=cv.nextElementSibling;
    if(!box||!box.classList||!box.classList.contains('a11y-data')){
      box=document.createElement('details');box.className='a11y-data';
      box.innerHTML='<summary>Show the numbers in this chart</summary><p></p><div class="a11y-scroll" tabindex="0" role="region"></div>';
      cv.parentNode.insertBefore(box,cv.nextSibling);
    }
    box.querySelector('p').textContent=title+(span?(', '+span.trim()):'')+'.'+last;
    var wrap=box.querySelector('.a11y-scroll');wrap.setAttribute('aria-label',title+' – numbers');
    var tbl=document.createElement('table');
    var cap=document.createElement('caption');cap.className='visually-hidden';cap.textContent=title;tbl.appendChild(cap);
    var thead=tbl.createTHead().insertRow();
    var th=document.createElement('th');th.scope='col';th.textContent=labels.length?'Period / item':'Point';thead.appendChild(th);
    names.forEach(function(n){var h=document.createElement('th');h.scope='col';h.textContent=n;thead.appendChild(h);});
    var tb=tbl.createTBody();
    var rows=labels.length||Math.max.apply(null,sets.map(function(d){return (d.data||[]).length;}).concat([0]));
    for(var r=0;r<Math.min(rows,400);r++){
      var tr=tb.insertRow();var c=document.createElement('th');c.scope='row';c.textContent=labels.length?fmt(labels[r]):String(r+1);tr.appendChild(c);
      sets.forEach(function(d,i){tr.insertCell().textContent=F[i]((d.data||[])[r]);});
    }
    wrap.replaceChildren(tbl);
  }
  Chart.register({id:'a11yDescribe',afterUpdate:function(chart){try{describe(chart);}catch(e){}}});
})();
