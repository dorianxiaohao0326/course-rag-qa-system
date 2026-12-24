<script setup>
import {ref,computed,onMounted} from 'vue'
import {BookOpen,MessagesSquare,LibraryBig,SlidersHorizontal,Search,ArrowUp,Plus,Upload,Trash2,FileText,ChevronRight,Paperclip,ShieldCheck,PanelLeft,Layers,ArrowUpRight,Check,RefreshCw} from '@lucide/vue'
import {api,position} from './api'
import Books from './Books.vue'
import testing from '../../data/samples/软件测试.md?raw'
import cycle from '../../data/samples/生命周期.txt?raw'

const pages=[['课程问答',MessagesSquare],['知识库',LibraryBig],['检索调试',Search],['模型设置',SlidersHorizontal]]
const samples=[['软件测试.md',testing],['生命周期.txt',cycle]]
const prompts=['什么是回归测试？','黑盒测试和白盒测试有什么区别？','瀑布模型和敏捷开发有什么区别？']
const tab=ref(0), menu=ref(false), docs=ref([]), busy=ref(false), notice=ref(''), error=ref('')
const question=ref(''), asked=ref(''), result=ref(null), k=ref(3), picker=ref(), opened=ref(null)
const cfg=ref({}), url=ref(''), model=ref(''), key=ref('')
const official='https://api.openai.com/v1'
const online=ref(false), models=ref([]), probe=ref('')
const savedKey=computed(()=>cfg.value.has_api_key && url.value.replace(/\/+$/,'')===cfg.value.base_url)
const reasons={TIMEOUT:'请求超时',AUTH_FAILED:'认证失败',QUOTA:'额度或频率受限',INVALID_CITATION:'模型引用无效',PROVIDER_ERROR:'模型服务异常'}
function editAddress(value){
  key.value=''
  url.value=value
  models.value=[]
  probe.value=''
}
function draft(){
  const data={base_url:url.value,model:model.value||null}
  if(key.value)data.api_key=key.value
  return data
}
function check(list){
  run(async()=>{
    probe.value=''
    if(list)models.value=[]
    const data=await api(list?'config/models':'config/test',{...draft(),consent:true})
    if(list){
      models.value=data.models
      probe.value=data.models.length?'获取到 '+data.models.length+' 个模型，请选择支持聊天的模型。':'没有可用列表，请手动输入模型名称。'
    }else probe.value='连接成功 · '+data.model+' · '+data.latency_ms+' ms'
  })
}
const total=computed(()=>docs.value.reduce((n,d)=>n+d.chunk_count,0))
const remaining=computed(()=>samples.filter(([name])=>!docs.value.some(d=>d.filename===name)))
function go(i){
  tab.value=i
  menu.value=false
  result.value=null
  question.value=asked.value=notice.value=error.value=''
  key.value=''
}
async function run(work){
  if(busy.value)return
  busy.value=true
  notice.value=error.value=''
  try{await work()}catch(e){error.value=e.message}finally{busy.value=false}
}
async function refresh(){
  docs.value=(await api('documents')).documents
}
function configure(data){
  editAddress(data.base_url)
  online.value=data.mode==='online'
  cfg.value=data
  url.value=data.base_url
  model.value=data.model || ''
  key.value=''
}
onMounted(()=>run(async()=>{await refresh();configure(await api('config'))}))
function upload(files){
  const list=Array.from(files)
  picker.value.value=''
  if(!list.length)return
  run(async()=>{
    let success=0
    const warnings=[],failed=[]
    for(const file of list){
      const body=new FormData()
      body.append('file',file)
      try{
        const data=await api('ingest',body)
        warnings.push(...data.warnings.map(w=>file.name+' · '+w))
        success++
      }catch(e){failed.push(file.name+' · '+e.message)}
    }
    await refresh()
    result.value=null
    notice.value=success?'已导入 '+success+' 份资料。'+warnings.slice(0,3).join('；'):''
    error.value=failed.join('；')
  })
}
function demo(){
  upload(remaining.value.map(([name,text])=>new File([text],name,{type:'text/plain'})))
}
function remove(doc){
  if(confirm('确认删除「'+doc.filename+'」及其全部片段？'))run(async()=>{
    await api('documents/'+doc.id,null,'DELETE')
    await refresh()
    result.value=null
    notice.value='已删除 '+doc.filename
  })
}
function ask(q=question.value){
  if(!q.trim())return
  run(async()=>{
    const data=await api('query',{question:q,task:tab.value===2?'search':'answer',top_k:k.value})
    result.value=data
    asked.value=q
    opened.value=null
    question.value=''
  })
}
function save(reset=false){
  run(async()=>{
    const patch=reset?{model:null,base_url:null,api_key:null,mode:'local'}:
      {...draft(),mode:online.value?'online':'local',consent:online.value}
    configure(await api('config',patch,'PATCH'))
    notice.value=reset?'已恢复后端默认配置':online.value?'已启用在线问答 · '+model.value:'已保存配置，当前为本地模式'
  })
}
</script>

<template>
<input hidden ref="picker" type="file" multiple accept=".pdf,.docx,.pptx,.txt,.md" @change="upload($event.target.files)">
<div v-if="menu" class="shade" @click="menu=false"></div>
<aside :class="{show:menu}">
  <div class="logo"><span><BookOpen :size="23"/></span>知页 <small>CourseQA</small></div>
  <button class="new" @click="go(0)" :disabled="busy"><Plus :size="19"/>新建问答</button>
  <nav>
    <button v-for="([name,icon],i) in pages" :key="name" :class="{active:tab===i}" @click="go(i)" :disabled="busy">
      <component :is="icon" :size="19"/>{{name}}<small v-if="i===1">{{docs.length}}</small>
    </button>
  </nav>
  <div class="sidebar-end">
    <button class="course" @click="go(1)" :disabled="busy">
      <span><Layers :size="19"/></span><div>软件工程<small>{{docs.length}} 份资料 · {{total}} 个片段</small></div><ChevronRight :size="15"/>
    </button>
    <small class="privacy"><ShieldCheck :size="15"/>课程资料保存在本机</small>
  </div>
</aside>
<main>
  <header>
    <button class="mobile" @click="menu=true" aria-label="打开菜单"><PanelLeft :size="20"/></button>
    <span>软件工程</span><ChevronRight :size="15"/><strong>{{pages[tab][0]}}</strong>
    <button class="state" @click="go(3)" :disabled="busy"><i></i>{{cfg.mode==='online'?'在线模式':'本地模式'}}</button>
  </header>
  <section :class="{chat:tab===0||tab===2}">
    <div role="status" v-if="busy||notice||error" class="message" :class="{error}">
      {{busy?'正在处理，请稍候…':[notice,error].filter(Boolean).join(' ')}}
    </div>
    <template v-if="tab===0||tab===2">
      <div class="intro" v-if="!result">
        <Books v-if="!tab"/>
        <Search v-else :size="42" color="#27725c"/>
        <h1>{{tab?'检索调试':'今天想复习什么？'}}</h1>
        <p>{{tab?'查看本地召回的原文、排名和相似度分数。':'围绕软件工程课件提问，点击引用即可核对原文。'}}</p>
        <div v-if="!docs.length" class="empty">
          <button class="primary" @click="picker.click()" :disabled="busy"><Upload :size="17"/>导入课程资料</button>
          <button class="outline" @click="demo" :disabled="busy"><BookOpen :size="17"/>载入示例课件</button>
        </div>
        <div class="suggest" v-else>
          <button v-for="q in prompts" :key="q" @click="ask(q)" :disabled="busy">{{q}}<ArrowUpRight :size="16"/></button>
        </div>
      </div>
      <article v-else>
        <div class="eyebrow">{{tab?'检索词':'我的问题'}}</div>
        <h2>{{asked}}</h2>
        <template v-if="!tab">
          <div class="answer-label"><BookOpen :size="18"/>{{result.mode_used==='online'?'在线回答':({refused:'证据不足',partial:'部分回答',answered:'原文摘录'})[result.status]}}</div>
          <p v-if="reasons[result.reason]">{{reasons[result.reason]}}，已回退到本地摘录。</p>
          <p v-if="result.status==='refused'">{{result.answer}}</p>
          <p v-if="result.status==='partial'">{{result.answer.split('\n\n')[0]}}</p>
          <div v-if="result.mode_used==='online'" class="quote"><template v-for="(part,i) in result.answer.split(/(\[\d+\])/g)" :key="i"><button v-if="i%2" class="ref" @click="opened=Number(part.slice(1,-1))">{{part}}</button><template v-else>{{part}}</template></template></div>
          <template v-else>
          <div class="quote" v-for="c in result.citations" :key="c.number">
            {{result.hits[c.number-1].text}}
            <button class="ref" @click="opened=opened===c.number?null:c.number">[{{c.number}}]</button>
          </div>
          </template>
        </template>
        <h3>{{tab?'检索结果':'参考来源'}} · {{result.hits.length}}</h3>
        <p v-if="tab&&!result.hits.length">{{docs.length?'未找到匹配片段，请调整关键词。':'请先导入课程资料。'}}</p>
        <div class="hit" v-for="h in result.hits" :key="h.chunk_id">
          <button @click="opened=opened===h.rank?null:h.rank">
            <b>[{{h.rank}}]</b><div>{{h.filename}}<small>{{position(h.location)}} · 片段 {{h.ordinal}}</small></div>
            <small v-if="tab">相似度 {{h.score.toFixed(3)}}</small><ChevronRight v-else :size="17"/>
          </button>
          <div class="source" v-if="tab||opened===h.rank">{{h.text}}</div>
        </div>
      </article>
      <div class="dock">
        <form @submit.prevent="ask()">
          <textarea v-model="question" maxlength="500" rows="2" :disabled="busy" :placeholder="tab?'输入要检索的关键词或问题…':'输入课程问题，例如：什么是回归测试？'" @keydown.enter.exact="!$event.isComposing && ($event.preventDefault(),ask())"></textarea>
          <footer>
            <button type="button" @click="picker.click()" :disabled="busy"><Paperclip :size="17"/>添加资料</button>
            <label>Top-K <select v-model="k" aria-label="Top-K"><option v-for="i in 10" :key="i" :value="i">{{i}}</option></select></label>
            <button class="send" :disabled="busy||!question.trim()" :aria-label="tab?'检索':'发送'"><ArrowUp :size="21"/></button>
          </footer>
        </form>
        <small>{{tab?'相似度反映文本匹配程度，不代表答案正确率。':'回答依据已导入的资料生成，请结合原文核对。'}}</small>
      </div>
    </template>
    <template v-if="tab===1">
      <h1>知识库</h1><p>导入课程资料后，即可在问答和检索中使用。</p>
      <button class="drop" :disabled="busy" @dragover.prevent @drop.prevent="upload($event.dataTransfer.files)" @click="picker.click()">
        <Upload :size="28"/>点击或拖放文件到这里
        <small>PDF、PPTX、DOCX、MD、TXT · 单文件不超过 20 MB</small>
      </button>
      <div class="row"><h3>课程资料 · {{docs.length}}</h3><button class="link" v-if="remaining.length" @click="demo" :disabled="busy">载入示例课件</button></div>
      <p v-if="!docs.length">还没有资料，可以先用示例课件体验问答。</p>
      <div class="doc" v-for="doc in docs" :key="doc.id"><FileText :size="21"/><div>{{doc.filename}}<small>{{doc.format.toUpperCase()}} · {{doc.chunk_count}} 个片段</small></div>
        <button :disabled="busy" @click="remove(doc)" aria-label="删除"><Trash2 :size="17"/></button>
      </div>
    </template>
    <template v-if="tab===3">
      <h1>模型设置</h1><p>支持 OpenAI 官方接口和兼容 Chat Completions 的中转站。</p>
      <form class="settings" @submit.prevent="save()">
        <fieldset :disabled="busy">
        <div class="row"><h3>服务配置</h3><div class="actions">
          <button type="button" class="outline" @click="editAddress('https://token.nbu.edu.cn/v1')">宁波大学</button>
          <button type="button" class="outline" @click="editAddress(official)">使用 OpenAI 官方地址</button>
        </div></div>
        <label>服务地址（Base URL）<input type="url" :value="url" @input="editAddress($event.target.value.trim())" required placeholder="https://api.openai.com/v1"></label>
        <p>填写服务商提供的 HTTPS 根地址，保留版本路径，无需添加 /chat/completions。</p>
        <label>API Key<input type="password" v-model.trim="key" @input="models=[];probe=''" autocomplete="off" :placeholder="savedKey?'已配置 · 留空保持不变':'请输入该服务专用密钥'"></label>
        <label>模型名称<input v-model.trim="model" @input="probe=''" placeholder="输入模型 ID，或从服务获取"></label>
        <select v-if="models.length" class="model-list" aria-label="选择可用模型" @change="model=$event.target.value;probe=''" :value="models.includes(model)?model:''">
          <option value="" disabled>选择可用模型（{{models.length}}）</option>
          <option v-for="id in models" :key="id" :value="id">{{id}}</option>
        </select>
        <p>下方操作会向上述地址发送密钥，不发送课件。测试会调用一次所填模型，可能产生少量费用。</p>
        <div class="actions">
          <button type="button" class="outline" @click="check(true)">获取模型列表</button>
          <button type="button" class="outline" @click="check(false)">测试连接</button>
        </div>
        <p v-if="probe" class="message" role="status">{{probe}}</p>
        <label class="toggle"><input type="checkbox" v-model="online">启用在线问答，同意将问题和相关证据片段发送至上述服务</label>
        <p>保存后生效。取消勾选并保存即可切回本地问答。会话配置仅保存在服务端内存。</p>
        <div class="row"><button class="primary" :disabled="busy"><Check :size="17"/>保存配置</button>
          <button type="button" @click="save(true)" :disabled="busy"><RefreshCw :size="16"/>恢复默认</button></div>
        </fieldset>
      </form>
    </template>
  </section>
</main>
</template>
