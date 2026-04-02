function getUsers() {
  const users = localStorage.getItem("medai_users");
  return users ? JSON.parse(users) : [];
}

function saveUsers(users) {
  localStorage.setItem("medai_users", JSON.stringify(users));
}

function setCurrentUser(user) {
  localStorage.setItem("medai_current_user", JSON.stringify(user));
}

function getCurrentUser() {
  const user = localStorage.getItem("medai_current_user");
  return user ? JSON.parse(user) : null;
}

function clearCurrentUser() {
  localStorage.removeItem("medai_current_user");
}

// =========================
// AUTHENTICATION CHECKS & ROUTE PROTECTION
// =========================

const PROTECTED_PAGES = ['foydalanish.html', 'simptom.html', 'ai.html'];

function isAuthenticated() {
  return getCurrentUser() !== null;
}

function checkAuthAndLoad() {
  const currentPage = window.location.pathname.split('/').pop();
  
  // Check if current page requires authentication
  if (PROTECTED_PAGES.includes(currentPage)) {
    if (!isAuthenticated()) {
      // Redirect to login with return URL
      const returnUrl = encodeURIComponent(window.location.href);
      window.location.href = `login.html?redirect=${returnUrl}&message=auth_required`;
      return false;
    }
  }
  
  // Update navigation based on auth state
  updateNavigation();
  
  // Load user-specific data if on protected page
  if (isAuthenticated() && currentPage === 'foydalanish.html') {
    loadUserInfo();
  }
  
  return true;
}

function updateNavigation() {
  const user = getCurrentUser();
  const userNav = document.getElementById('userNav');
  const userName = document.getElementById('userName');
  const usageLinks = document.querySelectorAll('a[href="foydalanish.html"]');
  
  if (user) {
    // User is logged in
    if (userNav) {
      userNav.style.display = 'flex';
      if (userName) {
        userName.textContent = user.name || user.phone;
      }
    }
    
    // Show usage links
    usageLinks.forEach(link => {
      link.style.display = 'inline-block';
    });
  } else {
    // User is not logged in
    if (userNav) {
      userNav.style.display = 'none';
    }
  }
}

function loadUserInfo() {
  const user = getCurrentUser();
  if (!user) return;
  
  const userName = document.getElementById('userName');
  if (userName) {
    userName.textContent = user.name || user.phone;
  }
}

function logoutUser() {
  clearCurrentUser();
  window.location.href = 'index.html';
}

// =========================
// REGISTRATION & LOGIN
// =========================

function registerUser() {
  const name = document.getElementById("registerName")?.value.trim();
  const phone = document.getElementById("registerPhone")?.value.trim();
  const password = document.getElementById("registerPassword")?.value.trim();
  const confirmPassword = document.getElementById("registerConfirmPassword")?.value.trim();
  const result = document.getElementById("registerResult");

  // Detect language from URL
  const path = window.location.pathname;
  let lang = 'uz';
  if (path.includes('-ru')) lang = 'ru';
  if (path.includes('-eng')) lang = 'en';

  const messages = {
    'uz': {
      fillAllFields: "Iltimos, barcha maydonlarni to'ldiring.",
      passwordTooShort: "Parol kamida 4 ta belgidan iborat bo'lsin.",
      passwordsMismatch: "Parollar bir xil emas.",
      userExists: "Bu telefon raqam bilan foydalanuvchi allaqachon mavjud.",
      success: "Ro'yxatdan o'tish muvaffaqiyatli. Endi login qiling."
    },
    'ru': {
      fillAllFields: "Пожалуйста, заполните все поля.",
      passwordTooShort: "Пароль должен содержать минимум 4 символа.",
      passwordsMismatch: "Пароли не совпадают.",
      userExists: "Пользователь с этим номером телефона уже существует.",
      success: "Регистрация успешна. Теперь войдите в систему."
    },
    'en': {
      fillAllFields: "Please fill in all fields.",
      passwordTooShort: "Password must be at least 4 characters.",
      passwordsMismatch: "Passwords do not match.",
      userExists: "A user with this phone number already exists.",
      success: "Registration successful. Please log in."
    }
  };

  const t = messages[lang];

  if (!name || !phone || !password || !confirmPassword) {
    result.style.color = "#ef4444";
    result.textContent = t.fillAllFields;
    return;
  }

  if (password.length < 4) {
    result.style.color = "#ef4444";
    result.textContent = t.passwordTooShort;
    return;
  }

  if (password !== confirmPassword) {
    result.style.color = "#ef4444";
    result.textContent = t.passwordsMismatch;
    return;
  }

  const users = getUsers();
  const userExists = users.some(user => user.phone === phone);

  if (userExists) {
    result.style.color = "#ef4444";
    result.textContent = t.userExists;
    return;
  }

  const newUser = {
    id: Date.now(),
    name,
    phone,
    password
  };

  users.push(newUser);
  saveUsers(users);

  result.style.color = "#10b981";
  result.textContent = t.success;

  // Redirect to appropriate login page
  const loginPage = lang === 'ru' ? 'login-ru.html' : lang === 'en' ? 'login-eng.html' : 'login.html';
  setTimeout(() => {
    window.location.href = loginPage;
  }, 1200);
}

function loginUser() {
  const phone = document.getElementById("loginPhone")?.value.trim();
  const password = document.getElementById("loginPassword")?.value.trim();
  const result = document.getElementById("loginResult");

  // Detect language from URL
  const path = window.location.pathname;
  let lang = 'uz';
  if (path.includes('-ru')) lang = 'ru';
  if (path.includes('-eng')) lang = 'en';

  const messages = {
    'uz': {
      emptyFields: "Telefon raqami va parolni kiriting.",
      invalidCredentials: "Telefon raqami yoki parol noto'g'ri.",
      success: "Kirish muvaffaqiyatli."
    },
    'ru': {
      emptyFields: "Введите номер телефона и пароль.",
      invalidCredentials: "Неверный номер телефона или пароль.",
      success: "Вход выполнен успешно."
    },
    'en': {
      emptyFields: "Please enter phone number and password.",
      invalidCredentials: "Invalid phone number or password.",
      success: "Login successful."
    }
  };

  const t = messages[lang];

  if (!phone || !password) {
    result.style.color = "#ef4444";
    result.textContent = t.emptyFields;
    return;
  }

  const users = getUsers();
  const foundUser = users.find(user => user.phone === phone && user.password === password);

  if (!foundUser) {
    result.style.color = "#ef4444";
    result.textContent = t.invalidCredentials;
    return;
  }

  setCurrentUser(foundUser);

  result.style.color = "#10b981";
  result.textContent = t.success;

  // Check if there's a redirect URL
  const urlParams = new URLSearchParams(window.location.search);
  const redirectUrl = urlParams.get('redirect');

  setTimeout(() => {
    if (redirectUrl) {
      window.location.href = decodeURIComponent(redirectUrl);
    } else {
      window.location.href = "foydalanish.html";
    }
  }, 900);
}

// =========================
// LOGIN PAGE MESSAGE HANDLING
// =========================

function showLoginMessage() {
  const urlParams = new URLSearchParams(window.location.search);
  const message = urlParams.get('message');
  
  // Detect language from URL
  const path = window.location.pathname;
  let lang = 'uz';
  if (path.includes('-ru')) lang = 'ru';
  if (path.includes('-eng')) lang = 'en';

  const messages = {
    'uz': "Iltimos, MedAI xizmatlaridan foydalanish uchun avval tizimga kiring.",
    'ru': "Пожалуйста, войдите в систему для доступа к сервисам MedAI.",
    'en': "Please log in to access MedAI services."
  };
  
  if (message === 'auth_required') {
    const result = document.getElementById("loginResult");
    if (result) {
      result.style.color = "#f59e0b";
      result.textContent = messages[lang];
    }
  }
}

// =========================
// EVENT LISTENERS
// =========================

document.addEventListener("DOMContentLoaded", () => {
  const currentPage = window.location.pathname;
  
  // Check auth on all pages
  checkAuthAndLoad();
  
  // Show login message if redirected
  if (currentPage.includes("login.html")) {
    showLoginMessage();
  }
});