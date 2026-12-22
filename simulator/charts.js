'use strict';
// No files, camera or network. The independent Y10 plane drives the overlays.
const chartData = {
  clips:[{name:'Rampa',start:0},{name:'Barras',start:0}], frames:30, step:1,
  zones:[[0,'#54268E'],[52,'#2846BC'],[205,'#1282CE'],[410,'#31C3B2'],
         [614,'#A9B4B7'],[768,'#F2D04B'],[921,'#F38935'],[1003,'#E92949']]
};

function toneTable(layer) {
  const result = new Uint8ClampedArray(1024);
  for(let n=0;n<1024;n++){
    const x=n/1023;
    // Reference chart rendering, not a camera profile or vendor LUT.
    const linear=x**2.4;
    if(layer==='red') result[n]=255*.224282*Math.log10(1+155.975327*(linear+.01));
    else if(layer==='nikon') result[n]=255/1023*(linear<.328
      ?650*Math.cbrt(linear+.0075):150*Math.log(linear)+619);
    else result[n]=255*(layer==='red709'?x**.90:x);
  }
  return result;
}

function chartFrame(scene,index,layer){
  const bars=[[1,1,1],[1,.92,.1],[.08,.87,.95],[.1,.80,.38],
              [.84,.22,.70],[.95,.18,.12],[.14,.36,.89],[.055,.055,.075]];
  const frame=new ImageData(640,360), pixels=frame.data;
  const y=new Uint16Array(640*360), tones=toneTable(layer);
  const center=320+260*Math.sin(2*Math.PI*index/chartData.frames);
  for(let row=0;row<360;row++){
    for(let col=0;col<640;col++){
      const k=row*640+col;
      let r,g,b;
      if(row>=282) r=g=b=Math.floor(col/40)/15;
      else if(!scene) r=g=b=col/639;
      else if(row>=218) r=g=b=1-col/639;
      else [r,g,b]=bars[Math.floor(col/80)];
      if((col-center)**2+(row-110)**2<32**2) r=g=b=1;
      y[k]=Math.round(1023*(.2126*r+.7152*g+.0722*b));
      pixels[4*k]=tones[Math.round(1023*r)];
      pixels[4*k+1]=tones[Math.round(1023*g)];
      pixels[4*k+2]=tones[Math.round(1023*b)];
      pixels[4*k+3]=255;
    }
  }
  return {frame,y};
}
