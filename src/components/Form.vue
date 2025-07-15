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
                :class="{ 'is-invalid': errors.username }"
                id="username" 
                required v-model="formData.username"
              >
              <div class="invalid-feedback">{{ errors.username }}</div>
            </div>
            <div class="col-6">
              <label for="password" class="form-label">Password</label>
              <input 
                type="password" 
                class="form-control" 
                :class="{ 'is-invalid': errors.password }"
                id="password" 
                minlength="4"
                maxlength="10"
                v-model="formData.password"
              >
              <div class="invalid-feedback">{{ errors.password }}</div>
            </div>
          </div>
          
          <!-- 复选框和下拉选择行 - 始终双列 -->
          <div class="row mb-3">
            <div class="col-6">
              <div class="form-check">
                <input 
                  type="checkbox" 
                  class="form-check-input"
                  :class="{ 'is-invalid': errors.isAustralian }"
                  id="isAustralian"
                  v-model="formData.isAustralian"
                >
                <label class="form-check-label" for="isAustralian">
                  Australian Resident
                </label>
                <div class="invalid-feedback">{{ errors.isAustralian }}</div>
              </div>
            </div>
            <div class="col-6">
              <label for="gender" class="form-label">Gender</label>
              <select 
                class="form-select" 
                :class="{ 'is-invalid': errors.gender }"
                id="gender" 
                v-model="formData.gender"
              >
                <option value="">Please select</option>
                <option value="male">Male</option>
                <option value="female">Female</option>
                <option value="other">Other</option>
              </select>
              <div class="invalid-feedback">{{ errors.gender }}</div>
            </div>
          </div>
          
          <!-- 文本域 -->
          <div class="mb-3">
            <label for="reason" class="form-label">Reason for joining</label>
            <textarea 
              class="form-control" 
              :class="{ 'is-invalid': errors.reason }"
              id="reason" 
              rows="3" 
              v-model="formData.reason"
            ></textarea>
            <div class="invalid-feedback">{{ errors.reason }}</div>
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
const errors = reactive({
  username: '',
  password: '',
  isAustralian: '',
  gender: '',
  reason: ''
});

const validateForm = () => {
  let isValid = true;
  
  // Reset errors
  Object.keys(errors).forEach(key => errors[key] = '');
  
  // Username validation
  if (!formData.username.trim()) {
    errors.username = 'Username is required';
    isValid = false;
  }
  
  // Password validation
  if (!formData.password) {
    errors.password = 'Password is required';
    isValid = false;
  } else if (formData.password.length < 4 || formData.password.length > 10) {
    errors.password = 'Password must be 4-10 characters';
    isValid = false;
  }
  
  // Australian Resident validation - must be checked
  if (!formData.isAustralian) {
    errors.isAustralian = 'You must be an Australian resident to proceed';
    isValid = false;
  }
  
  // Gender validation
  if (!formData.gender) {
    errors.gender = 'Please select a gender';
    isValid = false;
  }
  
  // Reason validation
  if (!formData.reason.trim()) {
    errors.reason = 'Reason is required';
    isValid = false;
  } else if (formData.reason.trim().length < 10) {
    errors.reason = 'Reason must be at least 10 characters';
    isValid = false;
  }
  
  return isValid;
};

const submitForm = () => {
  if (validateForm()) {
    submittedCards.value.push({ ...formData });
    console.log('Form submitted:', formData);
    clearForm();
  }
};

const clearForm = () => {
  formData.username = '';
  formData.password = '';
  formData.isAustralian = false;
  formData.gender = '';
  formData.reason = '';
  
  // Clear errors on reset
  Object.keys(errors).forEach(key => errors[key] = '');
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