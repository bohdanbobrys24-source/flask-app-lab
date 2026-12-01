const menuButton = document.querySelector('.menu-toggle');
const navLinks = document.querySelector('.nav-links');

menuButton.addEventListener('click', () => {
  const isOpen = navLinks.classList.toggle('open');
  menuButton.setAttribute('aria-expanded', String(isOpen));
  menuButton.textContent = isOpen ? '✕' : '☰';
});

navLinks.querySelectorAll('a').forEach((link) => {
  link.addEventListener('click', () => {
    navLinks.classList.remove('open');
    menuButton.setAttribute('aria-expanded', 'false');
    menuButton.textContent = '☰';
  });
});

document.querySelector('#year').textContent = new Date().getFullYear();

const dropdowns = document.querySelectorAll('.nav-dropdown');
dropdowns.forEach(d => d.addEventListener('toggle', () => {if(d.open) dropdowns.forEach(other => {if(other !== d) other.open=false;});}));
document.addEventListener('click', e => dropdowns.forEach(d => {if(!d.contains(e.target)) d.open=false;}));
document.addEventListener('keydown', e => {if(e.key==='Escape') dropdowns.forEach(d => d.open=false);});
