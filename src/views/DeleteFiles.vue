<!-- src/views/DeleteFiles.vue -->
<template>
    <div class="results-container">
      <header class="results-header">
        <h1>批量删除文件</h1>
        <div>
          <button @click="$router.push('/dashboard')" class="back-button">返回</button>
          <button @click="handleSignOut" class="signout-button">退出登录</button>
        </div>
      </header>
  
      <main class="results-main">
        <div class="panel">
          <p class="tip">将要删除的文件 URL 粘贴到下面（每行一个）。图片会同时尝试删除对应缩略图。</p>
          <textarea v-model="urlsRaw" placeholder="一行一个文件 URL，例如：
  https://birdtag-media.oss-cn-hangzhou.aliyuncs.com/uploads/xxx.jpg
  https://birdtag-media.oss-cn-hangzhou.aliyuncs.com/video/yyy.mp4"></textarea>
  
          <div class="actions">
            <button class="danger" :disabled="loading || !urls.length" @click="submit">
              {{ loading ? '删除中…' : `删除（${urls.length} 个）` }}
            </button>
            <button class="ghost" :disabled="loading && true" @click="urlsRaw = ''">清空</button>
          </div>
  
          <p v-if="error" class="error">❗{{ error }}</p>
  
          <div v-if="resp" class="result">
            <h3>删除结果</h3>
            <p v-if="resp.removed?.length">已删除 {{ resp.removed.length }} 个对象：</p>
            <ul v-if="resp.removed?.length">
              <li v-for="(k, i) in resp.removed" :key="i"><code>{{ k }}</code></li>
            </ul>
            <p v-else>后端未返回已删除项。</p>
          </div>
        </div>
      </main>
    </div>
  </template>
  
  <script setup>
  import { ref, computed } from 'vue'
  import api from '../utils/api'
  
  const urlsRaw = ref('')
  const loading = ref(false)
  const error = ref('')
  const resp = ref(null)
  
  const urls = computed(() =>
    urlsRaw.value
      .split(/\n+/)
      .map(s => s.trim())
      .filter(Boolean)
  )
  
  async function submit () {
    loading.value = true
    error.value = ''
    resp.value = null
    try {
      const r = await api.deleteFiles(urls.value)
      // 兼容 {code,msg,data} 或直接 data，两者 unwrap 已处理
      resp.value = r
    } catch (e) {
      error.value = e?.message || String(e)
    } finally {
      loading.value = false
    }
  }
  
  function handleSignOut () {
    localStorage.removeItem('authToken')
    window.location.assign('/login')
  }
  </script>
  
  <style scoped>
  .results-container { min-height: 100vh; background: #f9f9f9; }
  .results-header { display:flex; justify-content:space-between; align-items:center; padding:1rem 2rem; background:#fff; box-shadow:0 2px 4px rgba(0,0,0,.08); }
  .results-main { padding:2rem; max-width: 900px; margin: 0 auto; }
  .back-button, .signout-button { margin-left:.5rem; }
  .signout-button { padding:.5rem 1rem; background:#f44336; color:#fff; border:none; border-radius:4px; cursor:pointer; }
  .panel { background:#fff; border:1px solid #eee; border-radius:10px; padding:16px 20px; box-shadow:0 1px 2px rgba(0,0,0,.03); }
  textarea { width:100%; min-height:180px; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 13px; padding:10px; border:1px solid #ddd; border-radius:6px; }
  .actions { display:flex; gap:.5rem; margin-top:12px; }
  .danger { background:#e53935; color:#fff; border:none; padding:.6rem 1.2rem; border-radius:6px; cursor:pointer; }
  .ghost { background:transparent; border:1px solid #ccc; padding:.6rem 1.2rem; border-radius:6px; cursor:pointer; }
  .error { color:#b00020; margin-top:10px; }
  .result { margin-top:16px; }
  .result code { background:#f3f3f3; padding:2px 6px; border-radius:4px; }
  .tip { color:#666; margin-bottom:8px; }
  </style>