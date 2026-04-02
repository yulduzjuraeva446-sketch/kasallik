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

function registerUser() {
  const name = document.getElementById("registerName")?.value.trim();
  const email = document.getElementById("registerEmail")?.value.trim().toLowerCase();
  const password = document.getElementById("registerPassword")?.value.trim();
  const confirmPassword = document.getElementById("registerConfirmPassword")?.value.trim();
  const result = document.getElementById("registerResult");

  if (!name || !email || !password || !confirmPassword) {
    result.style.color = "#ef4444";
    result.textContent = "Iltimos, barcha maydonlarni to‘ldiring.";
    return;
  }

  if (password.length < 4) {
    result.style.color = "#ef4444";
    result.textContent = "Parol kamida 4 ta belgidan iborat bo‘lsin.";
    return;
  }

  if (password !== confirmPassword) {
    result.style.color = "#ef4444";
    result.textContent = "Parollar bir xil emas.";
    return;
  }

  const users = getUsers();
  const userExists = users.some(user => user.email === email);

  if (userExists) {
    result.style.color = "#ef4444";
    result.textContent = "Bu email bilan foydalanuvchi allaqachon mavjud.";
    return;
  }

  const newUser = {
    id: Date.now(),
    name,
    email,
    password
  };

  users.push(newUser);
  saveUsers(users);

  result.style.color = "#10b981";
  result.textContent = "Ro‘yxatdan o‘tish muvaffaqiyatli. Endi login qiling.";

  setTimeout(() => {
    window.location.href = "login.html";
  }, 1200);
}

function loginUser() {
  const email = document.getElementById("loginEmail")?.value.trim().toLowerCase();
  const password = document.getElementById("loginPassword")?.value.trim();
  const result = document.getElementById("loginResult");

  if (!email || !password) {
    result.style.color = "#ef4444";
    result.textContent = "Email va parolni kiriting.";
    return;
  }

  const users = getUsers();
  const foundUser = users.find(user => user.email === email && user.password === password);

  if (!foundUser) {
    result.style.color = "#ef4444";
    result.textContent = "Email yoki parol noto‘g‘ri.";
    return;
  }

  setCurrentUser(foundUser);

  result.style.color = "#10b981";
  result.textContent = "Kirish muvaffaqiyatli.";

  setTimeout(() => {
    window.location.href = "dashboard.html";
  }, 900);
}

function logoutUser() {
  clearCurrentUser();
  window.location.href = "login.html";
}

function loadDashboard() {
  const currentUser = getCurrentUser();

  if (!currentUser) {
    window.location.href = "login.html";
    return;
  }

  const userName = document.getElementById("userName");
  const profileName = document.getElementById("profileName");
  const profileEmail = document.getElementById("profileEmail");

  if (userName) userName.textContent = currentUser.name;
  if (profileName) profileName.textContent = currentUser.name;
  if (profileEmail) profileEmail.textContent = currentUser.email;
}

document.addEventListener("DOMContentLoaded", () => {
  if (window.location.pathname.includes("dashboard.html")) {
    loadDashboard();
  }
});