<template>
  <div class="login-container">
    <div class="login-card">
      <h2>BirdTag 登录</h2>
      <div v-if="errorMessage" class="error-message">{{ errorMessage }}</div>
      <form @submit.prevent="handleLogin">
        <div class="form-group">
          <label for="email">邮箱</label>
          <input
            id="email"
            v-model="email"
            type="email"
            required
            placeholder="请输入邮箱"
          />
        </div>
        <div class="form-group">
          <label for="password">密码</label>
          <input
            id="password"
            v-model="password"
            type="password"
            required
            placeholder="请输入密码"
          />
        </div>
        <button type="submit" :disabled="loading" class="login-button">
          {{ loading ? '登录中...' : '登录' }}
        </button>
      </form>
      <p class="signup-link">
        没有账户？<a href="#" @click.prevent="handleSignUp">注册</a>
      </p>
    </div>
  </div>
</template>

<script>
// 移除AWS相关导入
export default {
  name: 'Login',
  data() {
    return {
      email: '',
      password: '',
      loading: false,
      errorMessage: ''
    };
  },
  methods: {
    async handleLogin() {
      this.loading = true;
      this.errorMessage = '';
      
      try {
        // 这里替换为阿里云的认证逻辑
        // 示例：调用阿里云API进行认证
        const response = await fetch('https://dceadfb8582f48bfa99633289d5c69c9-cn-hangzhou.alicloudapi.com/login', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            email: this.email,
            password: this.password
          })
        });
        
        if (response.ok) {
          const data = await response.json();
          // 存储token
          localStorage.setItem('authToken', data.token);
          this.$router.push('/dashboard');
        } else {
          throw new Error('登录失败');
        }
      } catch (error) {
        this.errorMessage = error.message || '登录失败';
        console.error('登录错误:', error);
      } finally {
        this.loading = false;
      }
    },
    handleSignUp() {
      // 跳转到注册页面
      this.$router.push('/register');
    }
  }
};
</script>

<style scoped>
.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background-color: #f5f5f5;
}

.login-card {
  background: white;
  padding: 2rem;
  border-radius: 8px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
  width: 100%;
  max-width: 400px;
}

h2 {
  text-align: center;
  margin-bottom: 1.5rem;
  color: #333;
}

.form-group {
  margin-bottom: 1rem;
}

label {
  display: block;
  margin-bottom: 0.5rem;
  font-weight: bold;
}

input {
  width: 100%;
  padding: 0.75rem;
  border: 1px solid #ddd;
  border-radius: 4px;
  box-sizing: border-box;
}

.login-button {
  width: 100%;
  padding: 0.75rem;
  background-color: #4CAF50;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 1rem;
  margin-top: 1rem;
}

.login-button:disabled {
  background-color: #cccccc;
  cursor: not-allowed;
}

.error-message {
  color: #ff3333;
  margin-bottom: 1rem;
  text-align: center;
}

.signup-link {
  text-align: center;
  margin-top: 1rem;
}

a {
  color: #4CAF50;
  text-decoration: none;
}
</style>