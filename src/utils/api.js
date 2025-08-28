// src/utils/api.js
import aliyunConfig from './aliyun-config';

async function unwrap(resp) {
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
  const payload = await resp.json();
  // 兼容 {code,msg,data} 和 直接 data 两种
  if (payload && typeof payload === 'object' && 'code' in payload) {
    if (payload.code !== 0) throw new Error(payload.msg || '请求失败');
    return payload.data ?? null;
  }
  return payload;
}

const api = {
  async searchByTags(tags) {
    const authToken = localStorage.getItem('authToken');
    const response = await fetch(`${aliyunConfig.api.endpoint}/search`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${authToken || ''}`
      },
      body: JSON.stringify({ tags })
    });
    return unwrap(response);
  },

  async searchBySpecies(species) {
    const authToken = localStorage.getItem('authToken');
    const response = await fetch(`${aliyunConfig.api.endpoint}/search`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${authToken || ''}`
      },
      body: JSON.stringify({ tags: { [species]: 1 } })
    });
    return unwrap(response);
  },

  async searchByThumbnail(url) {
    const authToken = localStorage.getItem('authToken');
    const response = await fetch(`${aliyunConfig.api.endpoint}/resolve-thumbnail`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${authToken || ''}`
      },
      body: JSON.stringify({ thumbnail: url })
    });

    const data = await unwrap(response); // 期望 data = { full: '原图URL', ... }
    // 规范化成 Results 可用结构
    return {
      links: [data.full],
      items: [{ original_url: data.full, thumbnail_url: url }],
      count: 1
    };
  },

  async searchByFile(file) {
    const authToken = localStorage.getItem('authToken');
    const formData = new FormData();
    formData.append('file', file);
    const response = await fetch(`${aliyunConfig.api.endpoint}/search-by-file`, {
      method: 'POST',
      headers: { 'Authorization': `Bearer ${authToken || ''}` },
      body: formData
    });
    return unwrap(response);
  },

  async updateTags(operationData) {
    const authToken = localStorage.getItem('authToken');
    const response = await fetch(`${aliyunConfig.api.endpoint}/bulk-tag`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${authToken || ''}`
      },
      body: JSON.stringify(operationData)
    });
    return unwrap(response);
  },

  async deleteFiles(urls) {
    const authToken = localStorage.getItem('authToken');
    const response = await fetch(`${aliyunConfig.api.endpoint}/delete-files`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${authToken || ''}`
      },
      body: JSON.stringify({ urls })
    });
    return unwrap(response);
  }
};

export default api;