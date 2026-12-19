// 장별 카메라 자리와 나무의 상태. 페이지와 시험 도구가 함께 쓴다.
(function(){
  const CAM=[
    {a:-110,r:30,y:3,ty:5.2,pan:-8.5},        // 1 표지
    {a:-110,r:40,y:-6.6,ty:-6.6,pan:0},      // 2 걸어온 길(땅속 단면)
    {a:-84,r:33.7,y:5.6,ty:5,pan:-20},      // 3 성과1 불편(새싹이 돋음)
    {a:-102,r:13,y:1.6,ty:2.2,pan:-4.2},      // 4 질문(새싹)
    {a:-72,r:33.7,y:8.5,ty:8.1,pan:-13.6},    // 5 선택
    {a:-68,r:48,y:20.5,ty:21.8,pan:-23.9},    // 6 검색
    {a:-52,r:50,y:19.5,ty:19,pan:-24.9},      // 7 결과
    {a:-34,r:54,y:19,ty:19,pan:-24},          // 8 확산
    {a:56,r:50,y:15,ty:16,pan:-22.2},         // 9 성과2 문
    {a:62,r:62,y:15,ty:15.2,pan:-29.8},       // 10 결과
    {a:170,r:50,y:24,ty:25.8,pan:-16.1},      // 11 성과3 불편
    {a:178,r:54,y:25,ty:25,pan:-8},           // 12 해결
    {a:204,r:66,y:22,ty:22,pan:0},            // 13 확산
    {a:250,r:84,y:17,ty:19,pan:0},            // 14 정리
    {a:296,r:44,y:38,ty:37,pan:-22.8},          // 15 앞으로
    {a:338,r:78,y:11,ty:19.5,pan:-24.5}         // 16 마무리
  ];

  const INIT={lum:.5,sway:1,sd:0,sy:11,rp:0,shc:0,shv:0,r1:0,r2:0,r3:0,tk:0,la:0,lb:0,lc:0,kw:0,fu:0,fa:0,fb:0,fc:0,fk:0,ff:0,q1:0,q2:0,q3:0,q4:0,q5:0,hit:0,form:0,ffd:0,dawn:0,sun:0,rsv:0,rsa:0,bf:0};
  // FLY[n]: n장으로 날아가는 동안 바뀌는 값 · D[n]: n장 안에서 바뀌는 값
  const FLY=[{},{},{},{},{tk:.46},{},{fa:1},{},{tk:.66},{},{tk:.86,lc:.3},{},{tk:1},{kw:1,fk:1},{dawn:.4},{}];
  const D=[{lum:1,shc:1,shv:0,sd:1,sy:.35,rp:1},{r1:1,r2:1,r3:1},{tk:.1,sd:0},{},{la:.55},{la:1,fa:.25},{q1:1,q2:1},{q3:1},{lb:.6},{lb:1,fb:1,q4:1},{rsv:1},{rsa:1,lc:1,fc:1},{q5:1,kw:.55,fk:.35},{},{fu:1,ff:1},{dawn:1,sun:1,bf:1}];
  const S=[],E=[];let cur=Object.assign({},INIT);
  for(let n=0;n<CAM.length;n++){cur=Object.assign({},cur,FLY[n],CAM[n]);S.push(cur);cur=Object.assign({},cur,D[n]);E.push(cur);}
  window.CHOREO={CAM,INIT,FLY,D,S,E};
})();
