<!-- src/views/Results.vue -->
<template>
  <div class="results-container">
    <header class="results-header">
      <h1>查询结果</h1>
      <div>
        <button @click="$router.push('/dashboard')" class="back-button">返回</button>
        <button @click="handleSignOut" class="signout-button">退出登录</button>
      </div>
    </header>

    <main class="results-main">
      <!-- 优先用 items（含缩略图与元数据） -->
      <div v-if="results && results.items && results.items.length" class="results-grid">
        <div v-for="(rec, idx) in results.items" :key="'item-' + idx" class="result-item">
          <img
            v-if="rec.thumbnail_url"
            :src="rec.thumbnail_url"
            :alt="rec.original_key || ('结果 ' + (idx + 1))"
            @click="viewFullSize(rec.original_url || rec.thumbnail_url)"
            class="result-thumbnail"
          />
          <div v-else class="non-image-result">
            <p>无缩略图</p>
            <a :href="rec.original_url" target="_blank" class="download-link">打开原图</a>
          </div>
          <div class="meta">
            <div class="k">{{ rec.original_key || '—' }}</div>
            <div class="links">
              <a :href="rec.original_url" target="_blank">原图</a>
              <a v-if="rec.thumbnail_url" :href="rec.thumbnail_url" target="_blank" style="margin-left:8px;">缩略图</a>
            </div>
          </div>
        </div>
      </div>

      <!-- 兼容旧结构：仅 links -->
      <div v-else-if="results && results.links && results.links.length" class="results-grid">
        <div v-for="(link, index) in results.links" :key="'link-' + index" class="result-item">
          <img
            v-if="isImage(link)"
            :src="link"
            :alt="'结果 ' + (index + 1)"
            @click="viewFullSize(link)"
            class="result-thumbnail"
          />
          <div v-else class="non-image-result">
            <p>音频/视频文件</p>
            <a :href="link" download class="download-link">下载文件</a>
          </div>
        </div>
      </div>

      <div v-else class="no-results">
        <p>未找到匹配的结果</p>
      </div>

      <!-- tags 汇总与统计 -->
      <div v-if="results && (results.tags || results.count !== undefined)" class="summary">
        <div>总数：{{ results.count ?? (results.items?.length || results.links?.length || 0) }}</div>
        <div class="tags" v-if="results.tags">
          <span v-for="(cnt,tag) in results.tags" :key="tag" class="tag-chip">{{ tag }} ≥ {{ cnt }}</span>
        </div>
      </div>
    </main>
  </div>
</template>

<script>
export default {
  name: 'Results',
  data() {
    return { results: null };
  },
  mounted() {
    // Dashboard 传来的是 JSON.stringify(data)
    const raw = this.$route.query?.results;
  if (raw) {
    try {
      const parsed = JSON.parse(decodeURIComponent(raw));
      this.results = parsed?.items || parsed?.links || parsed?.tags || parsed?.count
        ? parsed
        : (parsed?.data || parsed);
    } catch (e) {
      console.error('解析结果失败:', e);
      this.results = null;
    }
    }
  },
  methods: {
    isImage(url) { return /\.(jpg|jpeg|png|gif|webp)$/i.test(url); },
    viewFullSize(url) { window.open(url, '_blank'); },
    handleSignOut() {
      localStorage.removeItem('authToken');
      this.$router.push('/login');
    }
  }
};
</script>

<style scoped>
.results-container { min-height: 100vh; background-color: #f9f9f9; }
.results-header {
  display:flex; justify-content:space-between; align-items:center;
  padding:1rem 2rem; background-color:#fff; box-shadow:0 2px 4px rgba(0,0,0,.1);
}
.back-button, .signout-button {
  padding: .5rem 1rem; color:#fff; border:0; border-radius:4px; cursor:pointer;
}
.back-button { background:#2196F3; margin-right:1rem; }
.signout-button { background:#f44336; }
.results-main { padding:2rem; max-width:1200px; margin:0 auto; }

.results-grid {
  display:grid; grid-template-columns:repeat(auto-fill, minmax(200px,1fr)); gap:1rem;
}
.result-item { background:#fff; border-radius:8px; overflow:hidden; box-shadow:0 2px 4px rgba(0,0,0,.1); }
.result-thumbnail { width:100%; height:200px; object-fit:cover; cursor:pointer; transition:transform .2s; }
.result-thumbnail:hover { transform: scale(1.02); }
.meta { padding:8px; font-size:12px; }
.summary { margin-top:16px; display:flex; gap:16px; align-items:center; flex-wrap:wrap; }
.tag-chip { display:inline-block; padding:2px 8px; border:1px solid #ccc; border-radius:12px; margin-right:6px; font-size:12px; }
</style>