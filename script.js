const contactButton = document.querySelector("#contact-button");
const contactMessage = document.querySelector("#contact-message");
const year = document.querySelector("#year");

contactButton.addEventListener("click", () => {
  contactMessage.textContent = "嗨！謝謝你來看我的網站。";
});

year.textContent = new Date().getFullYear();
