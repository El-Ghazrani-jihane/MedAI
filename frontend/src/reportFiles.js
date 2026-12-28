// Noms UTF-8 du serveur. Aucun identifiant technique visible dans le fichier.
export function reportFilename(response){
  const header=response.headers.get('content-disposition')||''
  const encoded=header.match(/filename\*=UTF-8''([^;]+)/i)?.[1]
  if(encoded){
    try{
      const name=decodeURIComponent(encoded)
      if(/^MedAI - Bilan - [^<>:"/\\|?*\x00-\x1f]{1,100}\.pdf$/u.test(name))return name
    }catch{}
  }
  return 'MedAI - Bilan.pdf'
}
export function downloadPdf(blob,filename){
  const url=URL.createObjectURL(blob),link=document.createElement('a')
  link.href=url;link.download=filename;document.body.appendChild(link);link.click();link.remove()
  setTimeout(()=>URL.revokeObjectURL(url),10000)
}
