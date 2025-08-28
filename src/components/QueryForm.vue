<!-- src/components/QueryForm.vue -->
<template>
  <div class="query-form">
    <div class="query-type-selector">
      <button
        v-for="type in queryTypes"
        :key="type.value"
        :class="['tab-btn', { active: activeQueryType === type.value }]"
        @click="activeQueryType = type.value"
      >
        {{ type.label }}
      </button>
    </div>

    <div v-if="activeQueryType === 'tags'" class="tag-query">
      <h3>按标签查询</h3>
      <div v-for="(tag, idx) in tags" :key="idx" class="tag-row">
        <input class="input" v-model="tag.name" placeholder="标签（如 crow）" />
        <input class="input input-count" v-model.number="tag.count" type="number" min="1" placeholder="最小出现次数" />
        <button class="btn btn-danger" v-if="tags.length > 1" @click="removeTag(idx)">移除</button>
      </div>
      <button class="btn btn-success" @click="addTag">+ 添加标签</button>
    </div>

    <div v-else-if="activeQueryType === 'species'" class="species-query">
      <h3>按物种查询</h3>
      <input class="input input-full" v-model="species" placeholder="输入鸟类物种（如 sparrow）" />
    </div>

    <div v-else-if="activeQueryType === 'thumbnail'" class="thumbnail-query">
      <h3>按缩略图URL查询</h3>
      <input class="input input-full" v-model="thumbnailUrl" placeholder="输入缩略图URL" />
      <p class="help-text">
        例如： https://birdtag-thumbnails.oss-cn-hangzhou.aliyuncs.com/thumbnails/1756213277327-crows_2.jpg
      </p>
      <div v-if="thumbnailPreview" class="thumbnail-preview">
        <img :src="thumbnailUrl" alt="缩略图预览" class="preview-image" />
        <p>缩略图预览</p>
      </div>
    </div>

    <div v-else-if="activeQueryType === 'file'" class="file-query">
      <h3>按文件（以图搜图）</h3>
      <input class="input" type="file" @change="handleQueryFileSelect" />
    </div>

    <button class="btn btn-primary search-button" :disabled="searching" @click="executeQuery">
      {{ searching ? '搜索中...' : '搜索' }}
    </button>
  </div>
</template>

<script>
import api from '../utils/api';

export default {
  name: 'QueryForm',
  data() {
    return {
      activeQueryType: 'tags',
      queryTypes: [
        { value: 'tags', label: '按标签查询' },
        { value: 'species', label: '按物种查询' },
        { value: 'thumbnail', label: '按缩略图查询' },
        { value: 'file', label: '按文件查询' }
      ],
      tags: [{ name: '', count: 1 }],
      species: '',
      thumbnailUrl: '',
      queryFile: null,
      searching: false,
      thumbnailPreview: false
    };
  },
  watch: {
    thumbnailUrl(newUrl) {
      this.thumbnailPreview = this.isValidImageUrl(newUrl);
    }
  },
  methods: {
    isValidImageUrl(url) {
      if (!url) return false;
      return url.startsWith('http') && /\.(jpg|jpeg|png|gif|webp)$/i.test(url);
    },
    addTag() { this.tags.push({ name: '', count: 1 }); },
    removeTag(i) { if (this.tags.length > 1) this.tags.splice(i, 1); },
    handleQueryFileSelect(e) { this.queryFile = e.target.files?.[0] || null; },

    async executeQuery() {
      this.searching = true;
      try {
        let data = null;

        if (this.activeQueryType === 'tags') {
          const tagQuery = {};
          this.tags.forEach(t => {
            if (t.name?.trim()) tagQuery[t.name.trim()] = Number(t.count) || 1;
          });
          if (Object.keys(tagQuery).length === 0) throw new Error('请至少填写一个标签');
          data = await api.searchByTags(tagQuery);

        } else if (this.activeQueryType === 'species') {
          if (!this.species.trim()) throw new Error('请输入鸟类物种');
          data = await api.searchBySpecies(this.species.trim());

        } else if (this.activeQueryType === 'thumbnail') {
          if (!this.thumbnailUrl.trim()) throw new Error('请输入缩略图 URL');
          data = await api.searchByThumbnail(this.thumbnailUrl.trim());

        } else if (this.activeQueryType === 'file') {
          if (!this.queryFile) throw new Error('请先选择文件');
          data = await api.searchByFile(this.queryFile);
        }

        // 把“纯 data”发给 Dashboard → Results
        this.$emit('search-complete', data);
      } catch (e) {
        console.error(e);
        alert(e.message || '查询失败');
      } finally {
        this.searching = false;
      }
    }
  }
};
</script>

<style scoped>
/* 容器与基础 */
.query-form {
  max-width: 960px;
  margin: 1rem auto;
  background: #fff;
  padding: 16px 20px;
  border: 1px solid #eee;
  border-radius: 10px;
  box-shadow: 0 1px 2px rgba(0,0,0,.03);
}

/* 顶部 tabs */
.query-type-selector {
  display: flex;
  gap: 8px;
  margin-bottom: 1rem;
  flex-wrap: wrap;
}
.tab-btn {
  padding: 8px 14px;
  background: #f6f8fa;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
  transition: all .15s ease;
}
.tab-btn:hover { background: #eef2f7; }
.tab-btn.active {
  background: #e8f2ff;
  color: #1976d2;
  border-color: #b3d7ff;
}

/* 分块标题 */
.tag-query h3,
.species-query h3,
.thumbnail-query h3,
.file-query h3 {
  margin: .25rem 0 0.75rem;
  font-size: 16px;
  font-weight: 600;
}

/* 标签行：三列布局（标签输入 / 次数 / 操作），自动换行 */
.tag-row {
  display: grid;
  grid-template-columns: 1fr 140px auto;
  gap: 16px;
  align-items: center;
  margin-bottom: 12px;
}
.input {
  width: 100%;
  padding: 10px 12px;
  font-size: 14px;
  border: 1px solid #dcdfe6;
  border-radius: 6px;
  box-sizing: border-box;
  outline: none;
  background: #fff;
  transition: border-color .15s ease, box-shadow .15s ease;
}
.input:focus {
  border-color: #2196F3;
  box-shadow: 0 0 0 3px rgba(33,150,243,.12);
}
.input-count {
  max-width: 160px;
}
.input-full {
  width: 100%;
}

/* 通用按钮 */
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 10px 14px;
  font-size: 14px;
  border-radius: 8px;
  border: 1px solid transparent;
  cursor: pointer;
  transition: all .15s ease;
}
.btn-primary {
  background-color: #2196F3;
  color: #fff;
}
.btn-primary:hover { filter: brightness(1.05); }
.btn-success {
  background-color: #22c55e;
  color: #fff;
}
.btn-success:hover { filter: brightness(1.05); }
.btn-danger {
  background-color: #ef4444;
  color: #fff;
}
.btn-danger:hover { filter: brightness(1.05); }

/* 其他区域 */
.help-text {
  font-size: 12px;
  color: #667085;
  margin-top: -4px;
  margin-bottom: 12px;
  background-color: #f8fafc;
  padding: 8px 10px;
  border-radius: 6px;
  border: 1px dashed #e5e7eb;
}
.thumbnail-preview {
  margin-top: 12px;
  text-align: center;
}
.preview-image {
  max-width: 220px;
  max-height: 220px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
}

/* 底部“搜索”按钮与间距 */
.file-query,
.thumbnail-query,
.species-query,
.tag-query {
  margin-bottom: 16px;
}
.search-button {
  min-width: 120px;
}
.search-button:disabled {
  background-color: #9ecaf7;
  cursor: not-allowed;
}

/* 移动端优化 */
@media (max-width: 640px) {
  .tag-row {
    grid-template-columns: 1fr; /* 竖排 */
  }
  .input-count {
    max-width: none;
  }
}
</style>