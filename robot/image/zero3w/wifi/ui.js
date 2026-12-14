const field = document.getElementById("password");
const show = document.getElementById("show");
show.hidden = false;
show.onclick = () => {
  field.type = field.type === "password" ? "text" : "password";
  show.textContent = field.type === "password" ? "显示" : "隐藏";
};
const form = document.querySelector("form");
const submit = document.getElementById("connect");
form.onsubmit = () => {
  submit.textContent = "正在提交…";
  submit.disabled = true;
};
window.addEventListener("pageshow", () => {
  submit.disabled = false;
  submit.textContent = "连接 Wi-Fi";
});
