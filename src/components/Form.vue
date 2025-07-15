<template>
  <div class="container mt-5">
    <div class="row">
      <div class="col-md-8 offset-md-2">
        <h1 class="text-center">User Information Form</h1>
        <form @submit.prevent="submitForm">
          <!-- 用户名和密码行 - 始终双列 -->
          <div class="row mb-3">
            <div class="col-6">
              <label for="username" class="form-label">Username</label>
              <input 
                type="text" 
                class="form-control" 
                id="username" 
                @blur="validateName(true)"
                @input="validateName(false)"
                v-model="formData.username"
              >
              <div v-if="errors.username" class="text-danger">{{ errors.username }}</div>
            </div>
            <div class="col-6">
              <label for="password" class="form-label">Password</label>
              <input 
                type="password" 
                class="form-control" 
                id="password" 
                @blur="validatePassword(true)"
                @input="validatePassword(false)"
                v-model="formData.password"
              >
              <div v-if="errors.password" class="text-danger">{{ errors.password }}</div>
            </div>
          </div>
          
          <!-- 复选框和下拉选择行 - 始终双列 -->
          <div class="row mb-3">
            <div class="col-6">
              <div class="form-check">
                <input 
                  type="checkbox" 
                  class="form-check-input"
                  id="isAustralian"
                  v-model="formData.isAustralian"
                >
                <label class="form-check-label" for="isAustralian">
                  Australian Resident
                </label>
              </div>
              <div v-if="errors.isAustralian" class="text-danger">{{ errors.isAustralian }}</div>
            </div>
            <div class="col-6">
              <label for="gender" class="form-label">Gender</label>
              <select 
                class="form-select" 
                id="gender" 
                v-model="formData.gender"
                @blur="validateGender(true)"
              >
                <option value="">Please select</option>
                <option value="male">Male</option>
                <option value="female">Female</option>
                <option value="other">Other</option>
              </select>
              <div v-if="errors.gender" class="text-danger">{{ errors.gender }}</div>
            </div>
          </div>
          
          <!-- 文本域 -->
          <div class="mb-3">
            <label for="reason" class="form-label">Reason for joining</label>
            <textarea 
              class="form-control" 
              id="reason" 
              rows="3" 
              v-model="formData.reason"
              @blur="validateReason(true)"
              @input="validateReason(false)"
            ></textarea>
            <div v-if="errors.reason" class="text-danger">{{ errors.reason }}</div>
          </div>
          
          <!-- 按钮组 -->
          <div class="text-center">
            <button type="submit" class="btn btn-primary me-2">Submit</button>
            <button 
              type="button" 
              class="btn btn-secondary"
              @click="clearForm"
            >
              Clear
            </button>
          </div>
        </form>
        
        <!-- 卡片显示区域 - 始终双列布局 -->
        <div class="row mt-5" v-if="submittedCards.length">
          <div class="row">
            <div 
              v-for="(card, index) in submittedCards" 
              :key="index" 
              class="col-6 mb-3"
            >
              <div class="card">
                <div class="card-header">
                  User Information
                </div>
                <ul class="list-group list-group-flush">
                  <li class="list-group-item">Username: {{ card.username }}</li>
                  <li class="list-group-item">Password: {{ card.password }}</li>
                  <li class="list-group-item">Australian Resident: {{ card.isAustralian ? 'Yes' : 'No' }}</li>
                  <li class="list-group-item">Gender: {{ card.gender }}</li>
                  <li class="list-group-item">Reason: {{ card.reason }}</li>
                </ul>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue';

const formData = reactive({
  username: '',
  password: '',
  isAustralian: false,
  gender: '',
  reason: ''
});

const submittedCards = ref([]);
const errors = ref({
  username: null,
  password: null,
  isAustralian: null,
  gender: null,
  reason: null
});

// 用户名验证
const validateName = (blur) => {
  if (formData.username.length < 3) {
    if (blur) errors.value.username = "Name must be at least 3 characters";
  } else {
    errors.value.username = null;
  }
};

// 密码验证
const validatePassword = (blur) => {
  const password = formData.password;
  const minLength = 8;
  
  if (password.length === 0) {
    if (blur) errors.value.password = "Password is required";
    return;
  }
  
  const hasUppercase = /[A-Z]/.test(password);
  const hasLowercase = /[a-z]/.test(password);
  const hasNumber = /\d/.test(password);
  const hasSpecialChar = /[!@#$%^&*(),.?":{}|<>]/.test(password);
  
  if (password.length < minLength) {
    if (blur) errors.value.password = `Password must be at least ${minLength} characters long.`;
  } else if (!hasUppercase) {
    if (blur) errors.value.password = "Password must contain at least one uppercase letter.";
  } else if (!hasLowercase) {
    if (blur) errors.value.password = "Password must contain at least one lowercase letter.";
  } else if (!hasNumber) {
    if (blur) errors.value.password = "Password must contain at least one number.";
  } else if (!hasSpecialChar) {
    if (blur) errors.value.password = "Password must contain at least one special character.";
  } else {
    errors.value.password = null;
  }
};

// 澳大利亚居民验证
const validateAustralian = (blur) => {
  if (!formData.isAustralian) {
    if (blur) errors.value.isAustralian = "You must be an Australian resident to register";
  } else {
    errors.value.isAustralian = null;
  }
};

// 性别验证
const validateGender = (blur) => {
  if (!formData.gender) {
    if (blur) errors.value.gender = "Please select your gender";
  } else {
    errors.value.gender = null;
  }
};

// 原因验证
const validateReason = (blur) => {
  if (formData.reason.length < 10) {
    if (blur) errors.value.reason = "Reason must be at least 10 characters";
  } else {
    errors.value.reason = null;
  }
};

// 提交表单
const submitForm = () => {
  // 验证所有字段（强制显示错误信息）
  validateName(true);
  validatePassword(true);
  validateAustralian(true);
  validateGender(true);
  validateReason(true);
  
  // 检查是否有任何错误
  const hasErrors = Object.values(errors.value).some(error => error !== null);
  
  if (!hasErrors) {
    submittedCards.value.push({ ...formData });
    console.log('Form submitted:', formData);
    clearForm();
  }
};

// 清除表单
const clearForm = () => {
  formData.username = '';
  formData.password = '';
  formData.isAustralian = false;
  formData.gender = '';
  formData.reason = '';
  
  // 清除所有错误状态
  errors.value.username = null;
  errors.value.password = null;
  errors.value.isAustralian = null;
  errors.value.gender = null;
  errors.value.reason = null;
};
</script>

<style scoped>
.card {
  border: 1px solid #ccc;
  border-radius: 10px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  margin-bottom: 15px;
}

.card-header {
  background-color: #275FDA;
  color: white;
  padding: 10px;
  border-radius: 10px 10px 0 0;
}

.list-group-item {
  padding: 10px;
}

/* 在小屏幕上调整内边距 */
@media (max-width: 576px) {
  .col-6 {
    padding-left: 5px;
    padding-right: 5px;
  }
  
  .card {
    margin-left: 5px;
    margin-right: 5px;
  }
}
</style>