function send(url,form) 
{
  const token=document.querySelector("meta[name=csrf]").content;

  return fetch(url,{method:"POST",headers:{"X-CSRFToken":token},body:form,});
}
