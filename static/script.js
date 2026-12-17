const $ = (s) => document.querySelector(s);
let currentCustomer = "Alex Morgan";
let busy = false;

function initials(name){ return name.split(/\s+/).map(x=>x[0]).slice(0,2).join("").toUpperCase(); }
function toast(text){ const el=$("#toast"); el.textContent=text; el.classList.add("show"); setTimeout(()=>el.classList.remove("show"),2600); }
function setCustomer(name){
  currentCustomer=name;
  $("#customerName").textContent=name;
  $("#customerAvatar").textContent=initials(name);
  $("#messageInput").placeholder=`Message ${name} about their issue…`;
  document.querySelectorAll(".customer-link").forEach(b=>b.classList.toggle("selected",b.dataset.customer===name));
  $("#chatArea").innerHTML=`<div class="date-divider"><span>NEW CONVERSATION</span></div><div class="welcome-card"><div class="sparkle">✦</div><div><strong>Ready to help ${name.split(" ")[0]}.</strong><p>Send a message. RecallDesk will search this customer's own memory bank.</p></div></div>`;
  renderMemories([]);
}
function addMessage(role,text){
  const row=document.createElement("div"); row.className=`message-row ${role}`;
  const content=document.createElement("div");
  const label=document.createElement("div"); label.className="message-label"; label.textContent=role==="user"?"YOU":"RECALLDESK AI";
  const bubble=document.createElement("div"); bubble.className="message-bubble"; bubble.textContent=text;
  content.append(label,bubble); row.append(content); $("#chatArea").append(row); $("#chatArea").scrollTop=$("#chatArea").scrollHeight;
}
function renderMemories(items){
  const list=$("#memoryList"); list.innerHTML="";
  $("#memoryCount").textContent=`${items.length} FOUND`;
  if(!items.length){list.innerHTML='<div class="empty-memory"><span>◈</span><p>No memories recalled yet.</p><small>Send a message to retrieve customer context.</small></div>';return;}
  items.forEach(item=>{
    const card=document.createElement("div"); card.className="memory-item";
    const type=document.createElement("div"); type.className="memory-type"; type.textContent=item.type||"CUSTOMER MEMORY";
    const p=document.createElement("p"); p.textContent=item.text||"";
    card.append(type,p); list.append(card);
  });
}
async function sendMessage(message){
  if(busy||!message.trim())return;
  busy=true; $("#sendBtn").disabled=true;
  addMessage("user",message);
  $("#messageInput").value="";
  $("#memoryStatusTitle").textContent="Searching customer memory…";
  $("#memoryStatusText").textContent="Retrieving relevant history before responding.";
  try{
    const response=await fetch("/api/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({customer:currentCustomer,message})});
    const data=await response.json();
    if(!response.ok)throw new Error(data.error+(data.detail?": "+data.detail:""));
    addMessage("agent",data.reply);
    renderMemories(data.memories||[]);
    const live=data.memory_mode==="hindsight";
    $("#memoryStatusTitle").textContent=live?"Hindsight memory connected":"Local demo memory active";
    $("#memoryStatusText").textContent=live?"Retrieved context and retained this conversation in Hindsight.":"This run uses local demo storage. Add Hindsight credentials for cloud memory.";
    toast(live?"Conversation saved to Hindsight":"Conversation saved in local demo mode");
  }catch(err){
    addMessage("agent","I couldn't complete that request. "+err.message);
    $("#memoryStatusTitle").textContent="Connection needs attention";
    $("#memoryStatusText").textContent="Check the API keys and the terminal running Flask.";
    toast("Request failed — check your setup");
  }finally{busy=false;$("#sendBtn").disabled=false;$("#messageInput").focus();}
}
$("#chatForm").addEventListener("submit",e=>{e.preventDefault();sendMessage($("#messageInput").value);});
$("#sampleBtn").addEventListener("click",()=>sendMessage("My Wi-Fi keeps disconnecting again."));
$("#newChatBtn").addEventListener("click",()=>setCustomer(currentCustomer));
document.querySelectorAll(".customer-link").forEach(b=>b.addEventListener("click",()=>setCustomer(b.dataset.customer)));
$("#memoryNav").addEventListener("click",()=>{$(".insights-panel").scrollIntoView({behavior:"smooth"});});
$("#messageInput").addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();$("#chatForm").requestSubmit();}});
(async()=>{
  try{
    const r=await fetch("/api/status");const s=await r.json();
    if(s.hindsight_connected&&s.groq_connected){$("#connectionText").textContent="AI + Hindsight connected";$(".status-pill i").style.background="#19b987";}
    else if(s.hindsight_connected){$("#connectionText").textContent="Hindsight connected · AI fallback";$(".status-pill i").style.background="#e3a23c";}
    else{$("#connectionText").textContent="Demo mode · API keys needed";}
  }catch(e){$("#connectionText").textContent="Backend unavailable";}
})();
