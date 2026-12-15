const box=document.querySelector("#recorder");
const mode=box.dataset.mode;

box.innerHTML="<button>Start</button> <button disabled>Stop</button> <p></p>";

const [go,end]=box.querySelectorAll("button");
const note=box.querySelector("p");

const chunks=[];
let recorder;




async function sound()
{
  const media=navigator.mediaDevices;

  if (mode!=="online")
  {
    return media.getUserMedia({audio:true});
  }


  const screen=await media.getDisplayMedia({video:{displaySurface:"monitor"},audio:true});
  const mic=await media.getUserMedia({audio:{echoCancellation:"all"}});

  const context=new AudioContext();
  
  const merger=context.createChannelMerger(2);
  const mixed=context.createMediaStreamDestination();

  context.createMediaStreamSource(mic).connect(merger,0,0);
  context.createMediaStreamSource(screen).connect(merger,0,1);
  merger.connect(mixed);

  return mixed.stream;
}




async function start()
{
  go.disabled=true;

  try
  {
    recorder=new MediaRecorder(await sound(),{audioBitsPerSecond:128000});
  }
  catch
  {
    note.textContent="Could not start, allow the microphone and share system audio if the meeting is online";
    go.disabled=false;
    return;
  }


  recorder.ondataavailable=(event)=>chunks.push(event.data);
  recorder.onstop=upload;
  recorder.start();

  setTimeout(()=>recorder.stop(),mode==="voice"?30000:1200000);

  note.textContent="Recording";
  end.disabled=false;
}




async function upload()
{
  note.textContent="Uploading";
  end.disabled=true;

  const form=new FormData();
  form.append("audio",new Blob(chunks));
  form.append("tracks",mode==="online"?2:1);

  const reply=await send(box.dataset.url,form).catch(()=>null);

  if (reply && reply.redirected)
  {
    location.href=reply.url;
    return;
  }


  note.textContent="Upload failed, press Retry";
  go.textContent="Retry";
  go.onclick=upload;
  go.disabled=false;
}


go.onclick=start;
end.onclick=()=>recorder.stop();
