/* Pasa los clips de las patitas del juego a cuadros de hueso, para exportar_glb.py.
   Uso: abrir el juego, esperar el menú, pegar todo esto en la consola y guardar lo que copia como tools/modelos/patita_clips.json
   Cada cuadro: posición y giro (cuaternión) del brazo, giro de la mano, giro de los dedos y cuánto se abren. Pata derecha, coordenadas del juego. */
(()=>{const A=ardilla.PATAS.A,T=THREE,m=.062,pw=new T.Vector3(),pd=new T.Vector3(),ez=new T.Vector3(0,0,1),q=new T.Quaternion(),gq=new T.Quaternion(),e=new T.Euler(0,0,0,'YXZ'),r=v=>+v.toFixed(4),sal={};
 for(const n in A){const c=A[n].getClip(),t=c.tracks[0],suma=n==='caer'||n==='dejar',N=t.times.length,base=A.reposo.getClip().tracks[0].values;sal[n]={dura:r(c.duration),cuadros:[]};
  for(let i=0;i<N;i++){const p=Array.from(t.values.slice(i*14+7,i*14+14));if(suma)for(let k=0;k<7;k++)p[k]+=base[7+k];const[x,y,z,pa,de,ab,yw]=p;
   q.setFromEuler(e.set(pa,yw,0));pw.set(0,0,m).applyQuaternion(q);pw.x+=x;pw.y+=y;pw.z+=z;pd.set(.215,-.45+(y+.3)*.3,.14+(z+.4)*.35).sub(pw).normalize();gq.setFromUnitVectors(ez,pd);
   const b=pw.clone().addScaledVector(pd,-m),h=gq.clone().invert().multiply(q);sal[n].cuadros.push([b.x,b.y,b.z,gq.x,gq.y,gq.z,gq.w,h.x,h.y,h.z,h.w,de,ab].map(r))}}
 const s=JSON.stringify(sal);typeof copy==='function'&&copy(s);return s})()
