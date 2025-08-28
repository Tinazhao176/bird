
<template>
  <div class="dashboard-container">
    <header class="dashboard-header">
      <h1>BirdTag 媒体管理系统</h1>
      <button @click="handleSignOut" class="signout-button">退出登录</button>
      <button class="danger" @click="$router.push('/delete')">批量删除</button>
    </header>

    <main class="dashboard-main">
      <div class="upload-section">
        <h2>上传媒体文件</h2>
        <FileUpload @upload-success="handleUploadSuccess" @upload-error="handleUploadError" />
      </div>

      <div class="query-section">
        <h2>查询媒体文件</h2>
        <QueryForm @search-complete="handleSearchComplete" />
      </div>

      <!-- 添加通知区域 -->
      <div v-if="notification.message" :class="['notification', notification.type]">
        {{ notification.message }}
      </div>
    </main>
  </div>
</template>

<script>
import FileUpload from '../components/FileUpload.vue';
import QueryForm from '../components/QueryForm.vue';

export default {
  name: 'Dashboard',
  components: {
    FileUpload,
    QueryForm
  },
  data() {
    return {
      notification: {
        message: '',
        type: 'info' // info, success, error
      }
    };
  },
  methods: {
    handleSignOut() {
      localStorage.removeItem('authToken');
      this.$router.push('/login');
    },
    handleUploadSuccess() {
      this.showNotification('文件上传成功，正在处理中...', 'success');
    },
    handleUploadError(error) {
      this.showNotification(`上传失败: ${error.message}`, 'error');
    },
    handleSearchComplete(results) {
      this.$router.push({
    name: 'Results',
    query: { 
      results: encodeURIComponent(JSON.stringify(results)) }
      });
    },
    showNotification(message, type = 'info') {
      this.notification = { message, type };
      setTimeout(() => {
        this.notification.message = '';
      }, 5000);
    }
  }
};
</script>

<style scoped>
/* 保持原有样式，添加通知样式 */
.notification {
  position: fixed;
  top: 20px;
  right: 20px;
  padding: 15px 20px;
  border-radius: 5px;
  color: white;
  z-index: 1000;
}

.notification.success {
  background-color: #4CAF50;
}

.notification.error {
  background-color: #f44336;
}

.notification.info {
  background-color: #2196F3;
}

.dashboard-container {
  min-height: 100vh;
  background-color: #f9f9f9;
}

.dashboard-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem 2rem;
  background-color: white;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.dashboard-header h1 {
  margin: 0;
  color: #333;
}

.signout-button {
  padding: 0.5rem 1rem;
  background-color: #f44336;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

.dashboard-main {
  padding: 2rem;
  max-width: 1200px;
  margin: 0 auto;
}

.upload-section, .query-section {
  background: white;
  padding: 1.5rem;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  margin-bottom: 2rem;
}

h2 {
  margin-top: 0;
  color: #333;
  border-bottom: 1px solid #eee;
  padding-bottom: 0.5rem;
}
</style>
