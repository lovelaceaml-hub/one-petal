import {Workbook, SpreadsheetFile, FileBlob} from "@oai/artifact-tool";
import {readFile,writeFile,mkdir} from "node:fs/promises";
import path from "node:path";

const input=JSON.parse(await readFile("data.json","utf8"));
const target=process.env.STUDIO_EXPORT;
if(!target||!path.isAbsolute(target))throw Error("Choose an absolute STUDIO_EXPORT outside the source checkout");
const inspectNative=process.argv.includes("--native");
const images=inspectNative?"checked":"views";
const wb=inspectNative?await SpreadsheetFile.importXlsx(await FileBlob.load("readback.xlsx")):Workbook.create();
const col=i=>String.fromCharCode(65+i);
const baseFont={name:"Arial",size:10,color:"#202124"};
const linkFont={name:"Arial",size:10,color:"#175276",underline:"single"};
const right="right",left="left";
const ink="#202124",gray="#ECEFF1";
const sheets=[],hyper={},controls={};
const num=(sh,addr,fmt)=>sh.getRange(addr).setNumberFormat(fmt);
function link(sh,ref,url){
  if(!url||!url.startsWith("https://"))throw Error("Missing reference "+sh.name+" "+ref);
  (hyper[sh.name]??={})[ref]=url;
  sh.getRange(ref).format.font=linkFont;
}
function val(sh,r,x){sh.getRange(r).values=[[x]]}
function fx(sh,r,x){sh.getRange(r).formulas=[[x]]}
function spec(name,title,heads,widths,rows,height,source,sourceName="Read source",pins=1){
  let bottom=rows.length+4,last=col(heads.length-1);
  let sh=inspectNative?wb.worksheets.getItem(name):wb.worksheets.add(name);
  sheets.push({name,rows:bottom,cols:heads.length,widths,height,pins,head:heads,visible:'A1:'+last+Math.min(8,bottom)});
  if(inspectNative)return sh;
  sh.showGridLines=false;
  const all=sh.getRange("A1:"+last+bottom);
  all.format.font=baseFont;
  all.format.verticalAlignment="center";
  all.format.wrapText=true;
  all.format.fill="#FFFFFF";
  all.format.rowHeightPx=height;
  widths.forEach((a,i)=>{sh.getRange(col(i)+"1:"+col(i)+bottom).format.columnWidthPx=a});
  sh.getRange("A1:"+last+1).format.rowHeightPx=9;
  sh.getRange("A2:"+last+2).format.rowHeightPx=32;
  sh.getRange("A3:"+last+3).format.rowHeightPx=24;
  sh.getRange("A4:"+last+4).format.rowHeightPx=34;
  sh.getRange("A2:"+last+2).format.wrapText=false;
  val(sh,"A2",title);sh.getRange("A2").format.font={...baseFont,size:14,bold:true,color:ink};
  val(sh,"A3",sourceName);sh.getRange("A3").format.wrapText=false;
  link(sh,"A3",source);
  const hr=sh.getRange("A4:"+last+"4");hr.values=[heads];
  hr.format.font={...baseFont,bold:true}; hr.format.fill=gray;
  sh.getRange("A5:"+last+bottom).values=rows;
  sh.freezePanes.freezeRows(4);
  if(pins)sh.freezePanes.freezeColumns(pins);
  return sh;
}
function marks(sh,n,index,offset,a){
  if(inspectNative)return;
  a.forEach((v,i)=>link(sh,col(index)+(i+offset),v[n]));
}
const b=input.bases;
const u=input.urls;
const front=[
 ["Morning","Watch","The current 1080p film runs 2 minutes and 42 seconds. The new picture begins at 2:27.","Shot plan"],
 ["Closing chapter","Ending","Play the ending with sound. Compare the same walkers before the lens blur using the study.","Study"],
 ["Creative direction","Visual recipes","Follow one of the 14 examples from the film. Find its lesson by the T code on Designs.","Field guide"],
 ["Setup and restoration","Set recovery","Use parts 01 to 08 for the set and guests, 09 to 11 for the prepared flower and stone.","Type guide"],
 ["Working record","Source code","Start with the current change notes. Write the new recipe before retiring an earlier one.","Record changes"],
 ["What changed","Count","What the figure represents","Open"],
 ["Master frames",null,"The edit groups cover the entire film. The visual ranges overlap at transitions.","Film files"],
 ["Walkers",null,"Each Blender visitor has a separate stride, cue and material. Visitor 11 glances back.","Cast and fleet"],
 ["Parked cars",null,"Eight body profiles occupy the marked layout. The view shows part of the lot.","Study"],
 ["Source entries",null,"Distinct descriptors in the production catalog. A row may describe a whole family of files.","Source ledger"],
 ["With SHA-256",null,"A digest was supplied in the catalog. Integrity and rights are separate checks.","Source policy"],
 ["Without a digest",null,"The Check column distinguishes local hashes, linked members and sources still to review.","Source checks"],
 ["Build inputs",null,"Independent build and download ledger. Do not add this figure to the source count.","Input ledger"],
 ["Earlier material","History","Earlier cuts, source clocks and out-of-date settings live separately. Keep the previous master.","Studio folder"]
];
const home=spec("Current","One Petal  /  Morning",["28 Dec 2026","Open","Working notes","Related"],[204,149,556,153],front,47,u["Release notes"],"Latest changes",0);
const fRows=input.files.map((r,i)=>[r[0],r[1],r[2],"Open"]);
const files=spec("Files","Private files",["Department","Item","How to use it","File"],[150,266,545,108],fRows,50,u["Studio folder"],"Studio folder");
marks(files,3,3,5,input.files);
const r=spec("Designs","Visual recipes",["Code","What to study","First example","Lessons","What to check","Method"],[141,269,125,112,420,102],input.designs.map(v=>v.slice(0,6)),65,u.Designs,"Open guide");
marks(r,6,5,5,input.designs);
const shots=spec("Shots","Edit groups",["Group","Material","First frame","Stop before","Seconds","Transition","Notes"],[139,219,107,109,98,432,103],input.shots.map(v=>v.slice(0,7)),87,b+"docs/studio/SCENES.md","Scene map");
marks(shots,7,6,5,input.shots);
const visual=spec("Visible","Visible ranges",["View","First frame","Stop before","What is on screen","How the views overlap"],[230,111,118,403,396],input.looks,78,b+"docs/studio/scenes.json","Timing record");
const type=spec("Type","Typography",["Layer","Face","Size, px","X, px","Y baseline, px","Track, em","Align","Timing or rule","Origin"],[182,184,91,83,129,115,93,199,124],input.type,36,u["Type guide"],"Full type guide");
const sound=spec("Sound","Spoken cues",["Words or cue","From, s","To, s","First frame","Last frame","Group","Duration, s"],[222,105,105,129,129,104,126],input.sound,32,input.extra.sound,"Approved cue list");
const cast=spec("Cast","Walking rigs",["Blender ID","Aisle","Height, m","Step, m","Beat, s","Cue, s","Hold, s","Jacket","Skirt or suit","Hair seed","Vertices","Triangles"],[145,90,107,100,102,97,93,119,124,111,107,115],input.cast,33,input.extra.input,"Raw settings");
const profiles=spec("Bodies","Vehicle designs",["Body","Length, m","Width, m","Height, m","Wheelbase, m","Track, m","Tire radius, m","Roof rails","Parked"],[170,110,108,108,131,109,135,111,113],input.fleet,33,b+"film/heart/sunrise/vehicles.py","Body profiles");
const cars=spec("Cars","Parked cars",["Vehicle ID","Row code","Body","Paint, sRGB","Size factor","Local X, m","Local Y, m","Yaw, rad"],[159,118,124,140,128,128,128,119],input.cars,31,input.extra.input,"Layout record");
for(const [name,title,table,file] of [["Sources","Source catalog",input.sources,"film/assets/SOURCES.csv"],["Inputs","Build inputs",input.packages,"tools/sources.csv"]]){
  const sh=spec(name,title,["Stable ID","Group","Resource","License summary","Use in this version","Digest","Source row","Check","SHA-256 in ledger"],[173,149,314,176,172,132,124,172,493],table.map(v=>[...v.slice(0,7),v[9],v[7]]),54,b+file,"Full ledger");
  marks(sh,8,6,5,table);
}
const history=spec("History","Prior editions",["Kind","Source","What to preserve","View"],[168,239,575,117],input.history.map(v=>[...v.slice(0,3),"Open"]),51,b+"docs/studio/archive/README.md","Older decisions");
marks(history,3,3,5,input.history);
if(!inspectNative){
  const second=home.getRange("A10:D10");second.format.fill=gray;second.format.font={...baseFont,bold:true};second.format.rowHeightPx=31;
  for(const a of [1,2,3,4,5]){
    let pos=a+4, dest=["","Watch","Ending","Designs","Set recovery","Source code"][a];
    link(home,"B"+pos,u[dest]);link(home,"D"+pos,u[front[a-1][3]]);
  }
  const evidence=input.files.find(v=>v[1]==="Source checks")?.[3]||b+"docs/studio/REGISTRY.md";
  [u["Film files"],input.extra.input,input.extra.walk,b+"film/assets/SOURCES.csv",b+"docs/studio/REGISTRY.md",evidence,b+"tools/sources.csv",u["Studio folder"]].forEach((url,i)=>link(home,"D"+(11+i),url));
  link(home,"B18",b+"docs/studio/archive/README.md");
  const explain=[
    ...[["Render notes","B3"],["Frame times","D3"]].filter(([label])=>u[label]).map(([label,addr])=>["Current",addr,label,u[label]]),
    ["Files","B3","Source files",u["Source code"]],
    ["Designs","B3","Technique library",u["Field guide"]],
    ["Shots","B3","Open the plan",u["Shot plan"]],
    ["Visible","D3","The views overlap across edit boundaries."],
    ["Type","B3","Font and gate data",b+"docs/studio/type.json"],
    ["Sound","B3","Mix method",b+"docs/studio/SOUND.md"],
    ["Cast","B3","Rig file",input.extra.roles],
    ["Cars","C3","Study view",input.extra.walk],
    ["Sources","C3","License and attribution notes",b+"docs/studio/REGISTRY.md"],
    ["Inputs","C3","Restoring the project",u["Set recovery"]],
    ["Bodies","B3","Lot layout",input.extra.input],
    ["History","C3","The current film and records stay in Current and Files."]
  ];
  for(let [s,a,label,url] of explain){let sh=wb.worksheets.getItem(s);val(sh,a,label);if(url)link(sh,a,url)}
  for(let [sh,addr,msg] of [[cast,"D2","Cue is relative to the shot start. Negative means earlier."],[sound,"D2","Approximate word timings at 24 frames per second."],[cars,"D2","Positions are measured from the set origin."],[profiles,"D2","Design dimensions exclude mirrors and parking variation."],[shots,"F2","Stop before is the first excluded frame."],[type,"D2","Screen coordinates at 1920 × 1080. Timing in seconds or frames."],[files,"C2","Private originals and review copies. Studio sources point to GitHub."],[r,"E2","Find each OP code in the guide and each T code in the lesson library."]]){
    val(sh,addr,msg);sh.getRange(addr).format.font={...baseFont,color:"#5F6368",size:9};sh.getRange(addr).format.wrapText=false;
  }
  for(let [sh,addr,format] of [[shots,"E5:E23","0.000"],[sound,"B5:C29","0.000"],[sound,"G5:G29","0.000"],[cast,"C5:C17","0.00"],[cast,"D5:E17","0.000"],[cast,"F5:G17","0.00;[Red](0.00);0.00"],[cast,"K5:L17","#,##0"],[profiles,"B5:G12","0.000"],[cars,"E5:H88","0.0000"],[type,"E5:E17","0.00"],[type,"F5:F17","0.000"]])num(sh,addr,format);
  for(let i=0;i<input.shots.length;i++)fx(shots,"E"+(i+5),"=(D"+(i+5)+"-C"+(i+5)+")/24");
  for(let i=0;i<input.fleet.length;i++)fx(profiles,"I"+(i+5),"=COUNTIF(Cars!$C$5:$C$88,A"+(i+5)+")");
  for(let i=0;i<input.sound.length;i++)fx(sound,"G"+(i+5),"=ROUND(C"+(i+5)+"-B"+(i+5)+",3)");
  const formulas=["=ROUND(SUM(Shots!E5:E23)*24,0)","=COUNTA(Cast!A5:A17)","=SUM(Bodies!I5:I12)","=COUNTA(Sources!A5:A543)",'=COUNTIF(Sources!F5:F543,"Recorded")',"=B14-B15","=COUNTA(Inputs!A5:A79)"];
  home.getRange("B11:B17").formulas=formulas.map(v=>[v]);
  num(home,"B11:B17","#,##0");
  home.getRange("B11:B17").format.horizontalAlignment="center";
  for(let [sh,list,letter,idx] of [[cast,input.cast,"H",7],[cast,input.cast,"I",8],[cars,input.cars,"D",3]]){
    list.forEach((r,i)=>{
      const clr=r[idx];if(!/^#[0-9A-F]{6}$/.test(clr))return;
      let [r1,g1,b1]=clr.slice(1).match(/../g).map(x=>parseInt(x,16));
      let cell=sh.getRange(letter+(i+5));cell.format.fill=clr;
      cell.format.font={...baseFont,color:.299*r1+.587*g1+.114*b1<141?"#FFFFFF":"#15191C"};
    });
  }
  for(let name of ["Sources","Inputs"]){
    let sh=wb.worksheets.getItem(name),m=name==="Sources"?543:79;
    sh.getRange("I5:I"+m).format.font={name:"Arial",size:9,color:"#454A50"};
  }
  wb.recalculate();
}
const inspected=await wb.inspect({kind:"table",sheetId:"Current",range:"A10:C17",maxChars:1400,tableMaxRows:8,tableMaxCols:3,tableMaxCellChars:35});
const report=await wb.inspect({kind:"match",searchTerm:"#REF!|#DIV/0!|#VALUE!|#N/A|#NAME\\?|#NUM!|#NULL!",options:{useRegex:true,maxResults:15},maxChars:700});
const actual=home.getRange("B11:B17").values.flat();
console.log("Dashboard",JSON.stringify(actual),"tabs",sheets.length,"matches",report.ndjson.slice(0,110));
if(JSON.stringify(actual)!==JSON.stringify([3888,13,84,539,453,86,75]))throw Error("Review counts");
if(/#REF!|#DIV\/0!|#VALUE!|#N\/A|#NAME\?|#NUM!|#NULL!/.test(report.ndjson))throw Error("Inspect formula flags");
const partial=shots.getRange("E5:E23").values.flat().reduce((a,b)=>a+b,0);
if(Math.abs(partial-162)>.000001)throw Error("Edit length");
await mkdir(images,{recursive:true});await mkdir(target,{recursive:true});
await writeFile(path.join(images,"summary.txt"),inspected.ndjson+"\n"+report.ndjson);
for(let s of sheets){
  let sh=wb.worksheets.getItem(s.name);
  let bound=sh.getRange("A4:"+col(s.cols-1)+4).values.flat();
  if(JSON.stringify(bound)!==JSON.stringify(s.head))throw Error("Header drift "+s.name);
  if(!sh.getRange("A"+s.rows).values[0][0])throw Error("Last row "+s.name);
  const pic=await wb.render({sheetName:s.name,range:s.name==="Current"?"A1:D18":s.visible,scale:.88,format:"png"});
  await writeFile(path.join(images,s.name+".png"),new Uint8Array(await pic.arrayBuffer()));
}
if(!inspectNative){
  const x=await SpreadsheetFile.exportXlsx(wb);await x.save(path.join(target,"register.xlsx"));
  await writeFile("labels.json",JSON.stringify({hyper,sheets}));
}
console.log("Verified and rendered "+sheets.length+" sheets");
