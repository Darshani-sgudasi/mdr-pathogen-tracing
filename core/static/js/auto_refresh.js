// static/js/auto_refresh.js
setInterval(function(){
  fetch('/core/alerts/count/')  // we need to implement this endpoint if desired
    .then(res => res.json())
    .then(data => {
      const el = document.getElementById('alert-count');
      if(el) el.innerText = data.count;
    });
}, 10000);
