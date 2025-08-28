[file name]: FileUpload.vue
[file content begin]
<template>
  <div class="file-upload">
    <input
      type="file"
      ref="fileInput"
      @change="handleFileSelect"
      multiple
      accept="image/*,video/*,audio/*"
      style="display: none"
    />
    <button @click="triggerFileInput" class="select-button">
      选择文件
    </button>
    
    <div v-if="selectedFiles.length > 0" class="selected-files">
      <h3>已选文件:</h3>
      <ul>
        <li v-for="(file, index) in selectedFiles" :key="index">
          {{ file.name }} ({{ formatFileSize(file.size) }})
          <button @click="removeFile(index)" class="remove-button">移除</button>
        </li>
      </ul>
      <button 
        @click="uploadFiles" 
        :disabled="uploading" 
        class="upload-button"
      >
        {{ uploading ? '上传中...' : '开始上传' }}
      </button>
    </div>
    
    <div v-if="uploadProgress > 0" class="progress-container">
      <div class="progress-bar">
        <div 
          class="progress-fill" 
          :style="{ width: uploadProgress + '%' }"
        ></div>
      </div>
      <span>{{ uploadProgress }}%</span>
    </div>
  </div>
</template>

<script>
import OSS from 'ali-oss';
import { aliyunConfig } from '../utils/aliyun-config';

function sanitizeFileName(name) {
  // 去除路径分隔符，规避中文空格等导致的 URL 问题
  return name.replace(/[\/\\]+/g, '_').replace(/\s+/g, '_');
}

// —— 当 file.type 缺失时的扩展名兜底 ——
const IMG_EXT = ['jpg','jpeg','png','gif','webp','bmp','tiff','avif'];
const VID_EXT = ['mp4','webm','ogg','mov','m4v','mkv'];
const AUD_EXT = ['mp3','wav','aac','flac','m4a','oga','ogg'];
function extOf(name='') {
  return name.toLowerCase().split('?')[0].split('#')[0].split('.').pop() || '';
}
function resolvePrefix(file) {
  const mime = file?.type || '';
  if (mime.startsWith('video/')) return 'video/';
  if (mime.startsWith('audio/')) return 'audio/';
  if (mime.startsWith('image/')) return 'uploads/';
  // 兜底：按扩展名判断
  const ext = extOf(file?.name);
  if (VID_EXT.includes(ext)) return 'video/';
  if (AUD_EXT.includes(ext)) return 'audio/';
  if (IMG_EXT.includes(ext)) return 'uploads/';
  return 'uploads/'; // 其他类型也放 uploads/
}

export default {
  name: 'FileUpload',
  data() {
    return {
      selectedFiles: [],
      uploading: false,
      uploadProgress: 0,
      client: null
    };
  },
  mounted() {
    // 初始化OSS客户端
    this.client = new OSS({
      region: aliyunConfig.oss.region,
      accessKeyId: aliyunConfig.oss.accessKeyId,
      accessKeySecret: aliyunConfig.oss.accessKeySecret,
      bucket: aliyunConfig.oss.bucket,
      endpoint: aliyunConfig.oss.endpoint
    });
  },
  methods: {
    triggerFileInput() {
      this.$refs.fileInput.click();
    },
    handleFileSelect(event) {
      this.selectedFiles = Array.from(event.target.files);
    },
    removeFile(index) {
      this.selectedFiles.splice(index, 1);
    },
    formatFileSize(bytes) {
      if (bytes === 0) return '0 Bytes';
      const k = 1024;
      const sizes = ['Bytes', 'KB', 'MB', 'GB'];
      const i = Math.floor(Math.log(bytes) / Math.log(k));
      return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    },
    async uploadFiles() {
      if (this.selectedFiles.length === 0) return;
      
      this.uploading = true;
      this.uploadProgress = 0;
      
      try {
        for (let i = 0; i < this.selectedFiles.length; i++) {
          const file = this.selectedFiles[i];
          //const fileName = `uploads/${Date.now()}-${file.name}`;
          // 按你的“对调”要求：视频 -> audio/，音频 -> video/；其余(含图片) -> uploads/
          //let prefix = 'uploads/';
          //if (file.type?.startsWith('video/')) prefix = 'audio/';
          //else if (file.type?.startsWith('audio/')) prefix = 'video/';
          //const fileName = `${prefix}${Date.now()}-${sanitizeFileName(file.name)}`;
          // 正确映射：视频 -> video/；音频 -> audio/；图片/其他 -> uploads/
          const prefix = resolvePrefix(file);
          const fileName = `${prefix}${Date.now()}-${sanitizeFileName(file.name)}`;
          
          // 使用阿里云OSS上传文件
          const result = await this.client.put(fileName, file, {
            progress: (p) => {
              this.uploadProgress = Math.round(p * 100);
            }
          });
          
          console.log('上传成功:', result);
          
          // 调用FC函数生成缩略图和标签
          //await this.invokeThumbnailGenerator(result.name);
          // 仅对图片生成缩略图（视频/音频不生成）
          if (file.type?.startsWith('image/')) {
            await this.invokeThumbnailGenerator(result.name);
          }
          // 调用后端API记录文件信息
          await this.recordFileInfo(result, file.type);
        }
        
        this.$emit('upload-success');
        this.selectedFiles = [];
        this.uploadProgress = 0;
        alert('所有文件上传成功！');
      } catch (error) {
        console.error('上传错误:', error);
        alert('文件上传失败: ' + error.message);
      } finally {
        this.uploading = false;
      }
    },
    
    async invokeThumbnailGenerator(fileName) {
      try {
        const authToken = localStorage.getItem('authToken');
       // const response = await fetch('https://your-fc-endpoint/thumbnail_generator', {
       // 用 aliyun-config 里的配置拼出 FC 调用地址
          const fcUrl = `${aliyunConfig.fc.endpoint}/2016-08-15/services/${aliyunConfig.fc.serviceName}/functions/${aliyunConfig.fc.functionName}/invocations`;
          const response = await fetch(fcUrl, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${authToken}`
          },
          body: JSON.stringify({
            bucket: aliyunConfig.oss.bucket,
            key: fileName,
            region: aliyunConfig.oss.region
          })
        });
        
        if (!response.ok) {
          throw new Error('缩略图生成失败');
        }
        
        const data = await response.json();
        console.log('缩略图生成成功:', data);
        return data;
      } catch (error) {
        console.error('调用FC函数错误:', error);
        // 可以选择是否抛出错误，或者只是记录错误继续执行
      }
    },
    
    async recordFileInfo(ossResult, fileType) {
      try {
        const authToken = localStorage.getItem('authToken');
        //const response = await fetch('https://your-api-endpoint/record-file', {
          const response = await fetch(`${aliyunConfig.api.endpoint}/record-file`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${authToken}`
          },
          body: JSON.stringify({
            fileName: ossResult.name,
            fileUrl: ossResult.url,
            fileType: fileType,
            //originalName: this.selectedFiles[0]?.name,
            originalName: this.selectedFiles.find(f => (`${ossResult.name}`.endsWith(sanitizeFileName(f.name))))?.name || '',
            uploadTime: new Date().toISOString()
          })
        });
        
        if (!response.ok) {
          throw new Error('记录文件信息失败');
        }
        
        console.log('文件信息记录成功');
      } catch (error) {
        console.error('记录文件信息错误:', error);
      }
    }
  }
};
</script>

<style scoped>
/* 保持原有样式不变 */
.file-upload {
  margin-top: 1rem;
}

.select-button {
  padding: 0.75rem 1.5rem;
  background-color: #4CAF50;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 1rem;
}

.selected-files {
  margin-top: 1rem;
}

.selected-files h3 {
  margin-bottom: 0.5rem;
}

.selected-files ul {
  list-style-type: none;
  padding: 0;
}

.selected-files li {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.5rem;
  background-color: #f9f9f9;
  border-radius: 4px;
  margin-bottom: 0.5rem;
}

.remove-button {
  background-color: #ff4444;
  color: white;
  border: none;
  border-radius: 4px;
  padding: 0.25rem 0.5rem;
  cursor: pointer;
}

.upload-button {
  margin-top: 1rem;
  padding: 0.75rem 1.5rem;
  background-color: #2196F3;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 1rem;
}

.upload-button:disabled {
  background-color: #cccccc;
  cursor: not-allowed;
}

.progress-container {
  margin-top: 1rem;
  display: flex;
  align-items: center;
}

.progress-bar {
  flex-grow: 1;
  height: 10px;
  background-color: #e0e0e0;
  border-radius: 5px;
  overflow: hidden;
  margin-right: 1rem;
}

.progress-fill {
  height: 100%;
  background-color: #4CAF50;
  transition: width 0.3s ease;
}
</style>
[file content end]