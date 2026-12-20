document.querySelectorAll('[data-confirm]').forEach(f=>f.onsubmit=()=>confirm(f.dataset.confirm))
const user=document.body.dataset.user, banner=document.querySelector('#alert'), btn=document.querySelector('#notify')
if(btn){
  function label(){
    btn.textContent=!window.Notification?'In-page alerts only':Notification.permission==='granted'?'Test notification':'Enable alerts'
  }
  label()
  btn.onclick=async()=>{
    try{
      if(!window.Notification || await Notification.requestPermission()!=='granted') throw Error()
      new Notification('MediTrack alerts enabled')
      label()
    }catch{alert('Device notifications unavailable. In-page alerts remain enabled.')}
  }
}
async function poll(){
  try{
    const r=await fetch('/due')
    if(r.redirected){location.replace('/login');return}
    const d=await r.json()
    if(String(d.uid)!==user){location.replace('/');return}
    if(d.day!==document.body.dataset.day && location.pathname==='/'){location.reload();return}
    if(d.ids.length){
      banner.hidden=false
      banner.textContent='Reminder · Check your '+d.clock+' IST schedule on Today.'
      const key=[user,d.day,d.clock,d.ids].join('-')
      if(localStorage.lastAlert!==key){
        localStorage.lastAlert=key
        if(window.Notification && Notification.permission==='granted'){
          try{new Notification('MediTrack',{body:'Check your daily schedule.',tag:key})}catch{}
        }
      }
    }else if(banner.dataset.offline){banner.hidden=true;delete banner.dataset.offline}
  }catch{
    banner.hidden=false
    banner.dataset.offline='1'
    banner.textContent='Reminder check failed. Check your connection.'
  }
}
if(user){poll();setInterval(poll,15000);window.addEventListener('focus',poll)}
