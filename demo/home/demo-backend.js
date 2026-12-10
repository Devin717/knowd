(function(){
const db={households:[],members:[],tags:[],taps:[],support_threads:[],support_messages:[],billing:[],kids:[],chores:[],chore_subs:[],rewards:[],reward_reqs:[],kid_sessions:[]};const uid=()=>crypto.randomUUID();
let user=null,listeners=[];const users={};
function Q(table){this.t=table;this.f=[];this.op='select';this.o=null;this.lim=null;this.one=false;this.payload=null;this.ret=false}
Q.prototype.select=function(){if(this.op==='select')this.op='select';else this.ret=true;return this};
Q.prototype.eq=function(k,v){this.f.push(r=>r[k]===v);return this};
Q.prototype.gte=function(k,v){this.f.push(r=>r[k]>=v);return this};
Q.prototype.order=function(k,o){this.o=[k,o&&o.ascending===false];return this};
Q.prototype.limit=function(n){this.lim=n;return this};
Q.prototype.single=function(){this.one=true;return this};
Q.prototype.in=function(k,v){this.f.push(r=>v.includes(r[k]));return this};
Q.prototype.maybeSingle=function(){this.maybe=true;return this};
Q.prototype.insert=function(p){this.op='insert';this.payload=p;return this};
Q.prototype.update=function(p){this.op='update';this.payload=p;return this};
Q.prototype.delete=function(){this.op='delete';return this};
Q.prototype.then=function(res,rej){try{res(this.run())}catch(e){rej(e)}};
Q.prototype.run=function(){const T=db[this.t];let rows;
 if(this.op==='insert'){const arr=(Array.isArray(this.payload)?this.payload:[this.payload]).map(r=>({id:uid(),created_at:new Date().toISOString(),user_id:user&&user.id,...r}));
   if(this.t==='tags')arr.forEach(r=>{r.sched_n=r.sched_n??null;r.remind=r.remind??null;r.assign=r.assign??null;r.critical=!!r.critical;r.room=r.room??null});
   T.push(...arr);rows=arr}
 else if(this.op==='update'){rows=T.filter(r=>this.f.every(f=>f(r)));rows.forEach(r=>Object.assign(r,this.payload))}
 else if(this.op==='delete'){rows=T.filter(r=>this.f.every(f=>f(r)));db[this.t]=T.filter(r=>!rows.includes(r))}
 else{rows=T.filter(r=>this.f.every(f=>f(r)));if(this.o){const[k,d]=this.o;rows=[...rows].sort((a,b)=>(a[k]>b[k]?1:-1)*(d?-1:1))}if(this.lim)rows=rows.slice(0,this.lim)}
 rows=JSON.parse(JSON.stringify(rows));
 return {data:this.maybe?(rows[0]||null):this.one?rows[0]:rows,error:this.one&&!rows[0]?{message:'not found'}:null}};

(function SEED(){
 const H='demo-home',now=Date.now(),hr=3600e3,day=864e5;
 const at=(dAgo,h,m)=>{const d=new Date(now-dAgo*day);d.setHours(h,m||0,0,0);return d.toISOString()};
 user={id:'u-devin',email:'demo@tapsolutely.com',user_metadata:{name:'Mom'}};users[user.email]=user;
 db.households.push({id:H,name:'The Rivera home',invite_code:'DEMO42',created_at:at(30,9)});
 db.members.push({household_id:H,user_id:'u-devin',name:'Mom',color:'#2f6bff',role:'owner',created_at:at(30,9)},
  {household_id:H,user_id:'u-alex',name:'Alex',color:'#ff9500',role:'adult',created_at:at(29,9)},
  {household_id:H,user_id:'u-rosa',name:'Grandma Rosa',color:'#ff2d55',role:'adult',created_at:at(20,9)});
 db.billing.push({household_id:H,plan:'family',status:'active',cycle:'y',current_period_end:new Date(now+300*day).toISOString(),trial_ends_at:null,cancel_at_period_end:false});
 const T=[['t1','Front door locked','door','blue','Entry','daily',null,null,true,'u-devin'],['t2','Took meds','pill','pink','Bathroom','daily',null,'09:00',false,'u-rosa'],['t3','Fed the dog','paw','orange','Kitchen','daily',null,null,false,null],['t4','Stove off','flame','red','Kitchen','daily',null,null,true,null],['t5','Watered plants','leaf','green','Living room','every',3,null,false,'u-alex'],['t6','Trash out','trash','teal','Garage','every',7,null,false,'u-alex'],['t7','AC filter changed','drop','indigo','Hallway','every',30,null,false,'u-devin']];
 T.forEach(([id,name,icon,color,room,st,n,remind,crit,assign],i)=>db.tags.push({id,household_id:H,name,icon,color,room,sched_type:st,sched_n:n,remind,critical:crit,assign,user_id:'u-devin',created_at:at(30,9,i)}));
 const tap=(tag,who,iso)=>db.taps.push({id:uid(),tag_id:tag,household_id:H,user_id:who,source:'nfc',created_at:iso});
 for(let d=6;d>=1;d--){tap('t1','u-devin',at(d,22,40));tap('t2','u-rosa',at(d,d===4?9:8,d===4?20:50));tap('t3',d%2?'u-alex':'u-devin',at(d,7,30));tap('t4','u-alex',at(d,19,15))}
 tap('t5','u-alex',at(2,18,0));tap('t6','u-alex',at(3,20,10));tap('t7','u-devin',at(24,11,0));
 const t=new Date(now);const todayH=t.getHours();
 if(todayH>=8)tap('t3','u-alex',at(0,7,25));
 if(todayH>=9)tap('t2','u-rosa',at(0,8,52));
 if(todayH>=20)tap('t4','u-alex',at(0,19,40));
 db.fp={[H]:{limit:2,bonus:3,goal_name:'Pizza Friday',goal_stars:60,goal_since:at(3,9)}};db.kids.push({id:'k-mia',household_id:H,name:'Mia',age:9,color:'#ff2d55',pin:'1234',stars:14,created_at:at(20,9)},{id:'k-leo',household_id:H,name:'Leo',age:6,color:'#34c759',pin:'1234',stars:6,created_at:at(20,9)});
 const ch=(id,kid,name,icon,color,stars,proof,repeat)=>db.chores.push({id,household_id:H,kid_id:kid,name,icon,color,stars,proof,repeat,created_at:at(20,9)});
 ch('c1','k-mia','Make your bed','shirt','blue',2,'after','daily');ch('c2','k-mia','Clean your room','book','indigo',5,'ba','weekly');ch('c3','k-mia','Feed the dog','paw','orange',2,'after','daily');
 ch('c4','k-leo','Brush teeth','tooth','teal',1,'after','daily');ch('c5','k-leo','Put toys away','tag','green',3,'after','daily');
 const img=(label,c)=>'data:image/svg+xml;utf8,'+encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="400" height="300"><rect width="400" height="300" fill="${c}"/><text x="200" y="160" font-family="sans-serif" font-size="28" fill="#fff" text-anchor="middle">${label}</text></svg>`);
 db.chore_subs.push({id:'s1',household_id:H,chore_id:'c2',kid_id:'k-mia',created_at:new Date(now-40*60e3).toISOString(),before_photo:img('Room · before','#8C7A5D'),before_at:new Date(now-70*60e3).toISOString(),after_photo:img('Room · after','#5B7C8D'),after_at:new Date(now-40*60e3).toISOString(),stars:5,status:'pending'},
  {id:'s2',household_id:H,chore_id:'c5',kid_id:'k-leo',created_at:new Date(now-15*60e3).toISOString(),before_photo:null,after_photo:img('Toys put away','#6E8B6A'),after_at:new Date(now-15*60e3).toISOString(),stars:3,status:'pending'},
  {id:'s3',household_id:H,chore_id:'c1',kid_id:'k-mia',created_at:at(1,7,50),after_photo:img('Bed made','#7D8FA8'),stars:2,status:'approved',reviewed_by:'u-devin',reviewed_at:at(1,8,10)});
 db.rewards.push({id:'r1',household_id:H,name:'30 min extra screen time',cost:10,icon:'tag',created_at:at(20,9)},{id:'r2',household_id:H,name:'Pick dinner',cost:15,icon:'bowl',created_at:at(20,9)},{id:'r3',household_id:H,name:'Movie night',cost:25,icon:'book',created_at:at(20,9)});
 db.reward_reqs.push({id:'q1',household_id:H,reward_id:'r1',kid_id:'k-mia',created_at:new Date(now-2*hr).toISOString(),status:'pending'});
 try{localStorage.setItem('knowd-hh',H)}catch(e){}
})();
window.KNOWD_MOCK={
 from:t=>new Q(t),
 rpc:(fn,a)=>Promise.resolve((()=>{
   if(fn==='create_household'){const h={id:uid(),name:a.p_name,invite_code:'ABC123',created_at:new Date().toISOString()};db.households.push(h);db.members.push({household_id:h.id,user_id:user.id,name:a.p_member_name,color:'#2f6bff',role:'owner',created_at:h.created_at});return{data:h.id,error:null}}

   const now=()=>new Date().toISOString(),err=m=>({data:null,error:{message:m}}),ok=d=>({data:d===undefined?null:d,error:null});
   const kidByTok=t=>{const s=db.kid_sessions.find(x=>x.token===t);return s&&db.kids.find(k=>k.id===s.kid_id)};
   const enabled=h=>{const b=db.billing.find(x=>x.household_id===h);return!!b&&['family','comp'].includes(b.plan)};
   if(fn==='add_kid'){if(!enabled(a.p_household))return err('Kids accounts come with Tapsolutely Family');if(!/^\d{4}$/.test(a.p_pin))return err('The PIN must be 4 numbers');const k={id:uid(),household_id:a.p_household,name:a.p_name,age:a.p_age,color:a.p_color,pin:a.p_pin,stars:0,created_at:now()};db.kids.push(k);return ok(k.id)}
   if(fn==='update_kid'){const k=db.kids.find(x=>x.id===a.p_kid);if(a.p_pin)k.pin=a.p_pin;return ok()}
   if(fn==='remove_kid'){db.kids=db.kids.filter(x=>x.id!==a.p_kid);return ok()}
   if(fn==='review_chore'){const s=db.chore_subs.find(x=>x.id===a.p_sub);if(s.status!=='pending')return err('This was already checked');s.reviewed_by=user.id;s.reviewed_at=now();if(a.p_ok){s.status='approved';db.kids.find(k=>k.id===s.kid_id).stars+=s.stars}else{s.status='returned';s.note=a.p_note||"Let's try that one again."}return ok()}
   if(fn==='decide_reward'){const r=db.reward_reqs.find(x=>x.id===a.p_req),w=db.rewards.find(x=>x.id===r.reward_id),k=db.kids.find(x=>x.id===r.kid_id);if(a.p_ok){if(k.stars<w.cost)return err('Not enough stars yet');k.stars-=w.cost;r.status='approved'}else r.status='declined';return ok()}
   if(fn==='kid_family'){const h=db.households.find(x=>x.invite_code===a.p_code);if(!h)return err("That code doesn't match a family");return ok({home:h.name,enabled:enabled(h.id),kids:db.kids.filter(k=>k.household_id===h.id).map(k=>({id:k.id,name:k.name,color:k.color}))})}
   if(fn==='kid_login'){const k=db.kids.find(x=>x.id===a.p_kid);if(k.pin!==a.p_pin)return ok({ok:false});const t=uid();db.kid_sessions.push({token:t,kid_id:k.id});return ok({ok:true,token:t,kid:{id:k.id,name:k.name,color:k.color}})}
   db.fp=db.fp||{};db.kp=db.kp||{};db.kg=db.kg||[];db.kb=db.kb||[];const dkey=()=>new Date().toDateString();
    const team=h=>{const f=db.fp[h];if(!f||!f.goal_name)return null;return{name:f.goal_name,need:f.goal_stars,since:f.goal_since,kids:db.kids.filter(k=>k.household_id===h).map(k=>({name:k.name,color:k.color,stars:db.chore_subs.filter(s=>s.kid_id===k.id&&s.status==='approved'&&s.reviewed_at>=f.goal_since).reduce((n,s)=>n+s.stars,0)+db.kg.filter(g=>g.kid===k.id&&g.star&&g.at>=f.goal_since).length+db.kb.filter(b=>b.kid===k.id&&b.at>=f.goal_since).reduce((n,b)=>n+b.stars,0)}))}};
    if(fn==='kid_play_state'){const k=kidByTok(a.p_token);if(!k)return err('KID_SIGNED_OUT');const f=db.fp[k.household_id]||{},p=db.kp[k.id]||{},td=db.kg.filter(g=>g.kid===k.id&&g.day===dkey());return ok({outfit:p.outfit||'none',game_xp:p.xp||0,games_today:td.length,game_stars_today:td.filter(g=>g.star).length,limit:f.limit??2,bonus:f.bonus||0,bonus_today:db.kb.some(b=>b.kid===k.id&&b.day===dkey()),team:team(k.household_id)})}
    if(fn==='kid_game_finish'){const k=kidByTok(a.p_token);if(!k)return err('KID_SIGNED_OUT');const f=db.fp[k.household_id]||{},lim=f.limit??2,sent=db.chore_subs.filter(s=>s.kid_id===k.id&&new Date(s.created_at).toDateString()===dkey()).length,td=db.kg.filter(g=>g.kid===k.id&&g.day===dkey());if(td.length>=sent)return err('NO_TICKETS');const got=td.filter(g=>g.star).length,give=!!a.p_won&&got<lim,xp=a.p_won?10:5;db.kg.push({kid:k.id,day:dkey(),star:give,at:now()});const p=db.kp[k.id]=db.kp[k.id]||{};p.xp=(p.xp||0)+xp;if(give)k.stars+=1;return ok({star:give,xp,limit:lim,game_stars_today:got+(give?1:0),games_today:td.length+1})}
    if(fn==='kid_set_outfit'){const k=kidByTok(a.p_token);const p=db.kp[k.id]=db.kp[k.id]||{};p.outfit=a.p_outfit;return ok(null)}
    if(fn==='kid_claim_bonus'){const k=kidByTok(a.p_token),f=db.fp[k.household_id]||{};if(!f.bonus)return ok({ok:false});if(db.kb.some(b=>b.kid===k.id&&b.day===dkey()))return ok({ok:false,already:true});const wd=[1,2,3,4,5].includes(new Date().getDay());const need=db.chores.filter(c=>c.kid_id===k.id&&(c.repeat==='daily'||(c.repeat==='weekdays'&&wd)));const done=need.filter(c=>db.chore_subs.some(s=>s.chore_id===c.id&&s.status==='approved'&&new Date(s.created_at).toDateString()===dkey()));if(!need.length||done.length<need.length)return ok({ok:false});db.kb.push({kid:k.id,day:dkey(),stars:f.bonus,at:now()});k.stars+=f.bonus;return ok({ok:true,stars:f.bonus})}
    db.ft=db.ft||{};if(!db.ktd){db.ktd={};const seed=[[18,3,1,2,1],[25,4,2,3,0],[12,2,1,1,1],[30,5,2,4,1],[22,3,1,2,0],[15,2,1,1,1]];db.kids.forEach((k,j)=>seed.forEach((r,i)=>{const d=new Date(Date.now()-(6-i)*864e5).toDateString();db.ktd[k.id+'|'+d]={minutes:Math.max(5,r[0]-j*6),feeds:r[1],baths:r[2],games:Math.max(0,r[3]-j),naps:r[4]}}))}
    const ktd=(k,d)=>db.ktd[k+'|'+d]||{minutes:0,feeds:0,baths:0,games:0,naps:0};
    const ftGet=h=>{const f=db.ft[h]||{};return{minutes:f.minutes||0,chores_first:!!f.chores_first,kids:db.kids.filter(k=>k.household_id===h).map(k=>({id:k.id,name:k.name,color:k.color,days:Array.from({length:7},(_,i)=>{const dd=new Date(Date.now()-(6-i)*864e5),ds=dd.toDateString(),t=ktd(k.id,ds);const subs=db.chore_subs.filter(s=>s.kid_id===k.id&&new Date(s.created_at).toDateString()===ds);return{day:dd.toISOString().slice(0,10),...t,chores:subs.length,approved:subs.filter(s=>s.status==='approved').length}})}))}};
    if(fn==='kid_tappy_state'){const k=kidByTok(a.p_token);if(!k)return err('KID_SIGNED_OUT');const f=db.ft[k.household_id]||{};const wk=Date.now()-7*864e5;
      return ok({minutes:f.minutes||0,chores_first:!!f.chores_first,used:ktd(k.id,dkey()).minutes,sent_today:db.chore_subs.filter(s=>s.kid_id===k.id&&new Date(s.created_at).toDateString()===dkey()).length,
        family:db.kids.filter(x=>x.household_id===k.household_id).map(x=>({name:x.name,color:x.color,me:x.id===k.id,stars_week:db.chore_subs.filter(s=>s.kid_id===x.id&&s.status==='approved'&&Date.parse(s.reviewed_at||0)>=wk).reduce((n,s)=>n+(+s.stars||0),0),chores_week:db.chore_subs.filter(s=>s.kid_id===x.id&&Date.parse(s.created_at)>=wk).length,xp:(db.kp[x.id]||{}).xp||0}))})}
    if(fn==='kid_tappy_log'){const k=kidByTok(a.p_token);if(!k)return err('KID_SIGNED_OUT');const key=k.id+'|'+dkey(),t=db.ktd[key]=db.ktd[key]||{minutes:0,feeds:0,baths:0,games:0,naps:0};
      t.minutes=Math.min(1440,t.minutes+Math.max(0,Math.min(30,a.p_minutes|0)));['feeds','baths','games','naps'].forEach(x=>t[x]+=Math.max(0,Math.min(50,a['p_'+x]|0)));return ok({used:t.minutes})}
    if(fn==='family_tappy_get')return ok(ftGet(a.p_household));
    if(fn==='family_tappy_save'){db.ft[a.p_household]={minutes:Math.max(0,Math.min(240,a.p_minutes|0)),chores_first:!!a.p_chores_first};return ok(ftGet(a.p_household))}
    if(fn==='family_play_get'){const f=db.fp[a.p_household]||{};return ok({limit:f.limit??2,bonus:f.bonus||0,team:team(a.p_household)})}
    if(fn==='family_play_save'){const prev=db.fp[a.p_household]||{},nm=(a.p_goal_name||'').trim()||null;db.fp[a.p_household]={limit:a.p_limit,bonus:a.p_bonus,goal_name:nm,goal_stars:nm?a.p_goal_stars:null,goal_since:nm?((a.p_new_goal||!prev.goal_since)?now():prev.goal_since):null};const f=db.fp[a.p_household];return ok({limit:f.limit,bonus:f.bonus,team:team(a.p_household)})}
    if(fn==='kid_state'){const k=kidByTok(a.p_token);if(!k)return err('KID_SIGNED_OUT');const mn=id=>{const m=db.members.find(x=>x.user_id===id);return m&&m.name};
     return ok({kid:{id:k.id,name:k.name,color:k.color,stars:k.stars},home:db.households.find(h=>h.id===k.household_id).name,enabled:enabled(k.household_id),
       chores:db.chores.filter(c=>c.kid_id===k.id),subs:db.chore_subs.filter(s=>s.kid_id===k.id).sort((x,y)=>x.created_at<y.created_at?1:-1).map(s=>({id:s.id,chore_id:s.chore_id,created_at:s.created_at,status:s.status,note:s.note,stars:s.stars,reviewed_at:s.reviewed_at,by:mn(s.reviewed_by)})),
       rewards:db.rewards.filter(r=>r.household_id===k.household_id),reqs:db.reward_reqs.filter(r=>r.kid_id===k.id)})}
   if(fn==='kid_submit'){const k=kidByTok(a.p_token),c=db.chores.find(x=>x.id===a.p_chore);if(c.proof==='ba'&&!a.p_before)return err('Take a before photo first');if(db.chore_subs.some(s=>s.chore_id===c.id&&s.status==='pending'))return err('This one is already waiting for a grown-up');
     const s={id:uid(),household_id:k.household_id,chore_id:c.id,kid_id:k.id,created_at:now(),before_photo:a.p_before,before_at:a.p_before_at,after_photo:a.p_after,after_at:a.p_after_at,stars:c.stars,status:'pending'};db.chore_subs.push(s);return ok(s.id)}
   if(fn==='kid_ask'){const k=kidByTok(a.p_token),r=db.rewards.find(x=>x.id===a.p_reward);if(k.stars<r.cost)return err('You need more stars for this one');db.reward_reqs.push({id:uid(),household_id:k.household_id,reward_id:r.id,kid_id:k.id,created_at:now(),status:'pending'});return ok()}
   if(fn==='kid_logout'){db.kid_sessions=db.kid_sessions.filter(x=>x.token!==a.p_token);return ok()}
   if(fn==='business_waitlist'){window._wl=a;return{data:null,error:null}}
   if(fn==='am_suspended')return{data:false,error:null};
   if(fn==='is_admin')return{data:true,error:null};
   if(fn==='support_mark_read'){const t=db.support_threads.find(x=>x.id===a.p_thread);if(t)t.customer_unread=false;return{data:null,error:null}}
   if(fn==='support_new'){const t={id:uid(),user_id:user.id,type:a.p_type,subject:a.p_body.slice(0,120),status:'open',started_by_admin:false,customer_unread:false,created_at:new Date().toISOString(),updated_at:new Date().toISOString()};db.support_threads.push(t);db.support_messages.push({id:uid(),thread_id:t.id,owner_id:user.id,from_admin:false,body:a.p_body,created_at:new Date().toISOString()});
     setTimeout(()=>{db.support_messages.push({id:uid(),thread_id:t.id,owner_id:user.id,from_admin:true,body:'Thanks! (admin reply)',created_at:new Date().toISOString()});t.customer_unread=true;t.status='pending'},50);return{data:t.id,error:null}}
   if(fn==='support_reply'){db.support_messages.push({id:uid(),thread_id:a.p_thread,owner_id:user.id,from_admin:false,body:a.p_body,created_at:new Date().toISOString()});return{data:null,error:null}}
   if(fn==='join_household'){const h=db.households.find(x=>x.invite_code===a.p_code.toUpperCase());if(!h)return{data:null,error:{message:'That invite code was not found'}};return{data:h.id,error:null}}
 })()),
 auth:{getSession:async()=>({data:{session:user?{user}:null}}),
   signUp:async({email,options})=>{user={id:uid(),email,user_metadata:options.data};users[email]=user;setTimeout(()=>listeners.forEach(l=>l('SIGNED_IN',{user})));return{data:{session:{user}},error:null}},
   signInWithPassword:async({email})=>{user=users[email]||{id:uid(),email,user_metadata:{}};users[email]=user;setTimeout(()=>listeners.forEach(l=>l('SIGNED_IN',{user})));return{error:null}},
   signOut:async()=>{user=null;listeners.forEach(l=>l('SIGNED_OUT',null))},
   onAuthStateChange:cb=>{listeners.push(cb);return{data:{subscription:{unsubscribe(){}}}}}},
 functions:{invoke:async(name,o)=>{window._inv={name,body:o.body};if(window._invFail)return{data:null,error:{context:{json:async()=>({error:'We couldn\'t cancel your subscription, so nothing was deleted. Try again in a minute.'})}}};return{data:{ok:true},error:null}}},
 channel:()=>{const c={on(){return c},subscribe(){return c}};return c},removeChannel:async()=>{},
 _db:db,_seedOther(hid,tagId){const o={id:uid()};db.members.push({household_id:hid,user_id:o.id,name:'Jordan',color:'#ff9500',role:'adult',created_at:new Date().toISOString()});db.taps.push({id:uid(),tag_id:tagId,household_id:hid,user_id:o.id,source:'nfc',created_at:new Date(Date.now()-3600e3).toISOString()});}
};})();
