// Replace the empty string with the actual HTTPS App URL after deploying.
const SPACE_URL = '';
if(SPACE_URL.startsWith('https://')){const a=document.getElementById('launch');a.href=SPACE_URL;a.hidden=false;document.getElementById('notconfigured').hidden=true;}
