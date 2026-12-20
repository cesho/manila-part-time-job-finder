// Manila Part-Time Job Finder: Google Apps Script endpoint.
// 1) Set NOTIFICATION_EMAIL and SHARED_SECRET.
// 2) Run setup() once and authorize.
// 3) Deploy > New deployment > Web app > Execute as Me > Access Anyone.
// 4) Put deployed /exec URL and same secret in Python .env.
const NOTIFICATION_EMAIL = "PUT_YOUR_EMAIL_ADDRESS_HERE";
const SHARED_SECRET = "REPLACE_WITH_A_LONG_RANDOM_SECRET";
const SPREADSHEET_NAME = "Manila Part-Time Job Finder";
const SHEET_NAME = "Jobs";

function setup() {
  const props = PropertiesService.getScriptProperties();
  let id = props.getProperty("SPREADSHEET_ID");
  let ss = id ? SpreadsheetApp.openById(id) : SpreadsheetApp.create(SPREADSHEET_NAME);
  if (!id) props.setProperty("SPREADSHEET_ID", ss.getId());
  let sh = ss.getSheetByName(SHEET_NAME) || ss.insertSheet(SHEET_NAME);
  if (sh.getLastRow() === 0) {
    sh.appendRow(["Discovered At","Job Title","Company / Source","Location",
      "Work Arrangement","Published","Summary","Application Link","Job ID"]);
    sh.setFrozenRows(1);
    sh.getRange(1,1,1,9).setFontWeight("bold");
  }
  Logger.log("Spreadsheet ready: " + ss.getUrl());
  return ss.getUrl();
}

function doGet() {
  return output({ok:true,service:"Manila Part-Time Job Finder"});
}

function doPost(e) {
  try {
    if (!e || !e.postData || !e.postData.contents) return output({ok:false,error:"Missing body"});
    const p = JSON.parse(e.postData.contents);
    if (!p || p.secret !== SHARED_SECRET) return output({ok:false,error:"Unauthorized"});
    const id = PropertiesService.getScriptProperties().getProperty("SPREADSHEET_ID");
    if (!id) return output({ok:false,error:"Run setup() first"});
    if (!NOTIFICATION_EMAIL || NOTIFICATION_EMAIL.indexOf("@") < 1 ||
        NOTIFICATION_EMAIL === "PUT_YOUR_EMAIL_ADDRESS_HERE")
      return output({ok:false,error:"Set NOTIFICATION_EMAIL in Code.gs"});

    const ss = SpreadsheetApp.openById(id), sh = ss.getSheetByName(SHEET_NAME);
    const jobs = Array.isArray(p.jobs) ? p.jobs : [];
    const last = sh.getLastRow(), seen = new Set();
    if (last > 1) sh.getRange(2,9,last-1,1).getValues().forEach(r => {if(r[0])seen.add(String(r[0]));});
    const fresh = [];
    jobs.forEach(j => {
      if (!j || !j.url || !j.title) return;
      const jid = sha256(String(j.url).trim().toLowerCase());
      if (seen.has(jid)) return;
      seen.add(jid);
      fresh.push({id:jid,title:String(j.title).slice(0,300),
        source:String(j.company_or_source||"").slice(0,200),
        location:String(j.location||"").slice(0,200),
        mode:String(j.work_mode||"").slice(0,100),
        published:String(j.published||"").slice(0,100),
        summary:String(j.summary||"").slice(0,1000),
        url:String(j.url||"").slice(0,1500)});
    });
    if (fresh.length) {
      sh.getRange(sh.getLastRow()+1,1,fresh.length,9).setValues(fresh.map(j =>
        [new Date(),j.title,j.source,j.location,j.mode,j.published,j.summary,j.url,j.id]));
      emailDigest(fresh,ss.getUrl());
    }
    return output({ok:true,received_count:jobs.length,new_count:fresh.length,spreadsheet_url:ss.getUrl()});
  } catch(err) {
    return output({ok:false,error:String(err && err.message ? err.message : err)});
  }
}

function emailDigest(jobs, sheetUrl) {
  const date = Utilities.formatDate(new Date(),"Asia/Manila","dd MMM yyyy");
  const subject = "Manila Part-Time Jobs: "+jobs.length+" new listing(s) - "+date;
  let plain = "Manila Part-Time Job Finder\\nDaily scan: "+date+
    "\\nNew matching listings: "+jobs.length+"\\n\\n";
  const items = jobs.slice(0,40).map((j,i) => {
    plain += (i+1)+". "+j.title+"\\nSource: "+j.source+"\\nLocation: "+j.location+
      "\\nWork arrangement: "+j.mode+"\\nPublished: "+(j.published||"Not provided")+
      "\\nApply / view: "+j.url+"\\n\\n";
    return "<li><b>"+esc(j.title)+"</b><br>Source: "+esc(j.source)+
      "<br>Location: "+esc(j.location)+"<br>Work arrangement: "+esc(j.mode)+
      "<br>Published: "+esc(j.published||"Not provided")+
      '<br><a href="'+esc(j.url)+'">View listing / apply</a></li>';
  }).join("<br>");
  plain += "\\nComplete tracker: "+sheetUrl+"\\nVerify each listing and employer before applying.";
  const htmlBody = "<h2>Manila Part-Time Job Finder</h2><p>Daily scan: "+date+
    "<br>New listings: "+jobs.length+"</p><ol>"+items+"</ol><p><a href=\""+
    esc(sheetUrl)+"\">Open Google Sheets job tracker</a></p><p>Verify listings before applying.</p>";
  MailApp.sendEmail({to:NOTIFICATION_EMAIL,subject:subject,body:plain,htmlBody:htmlBody,
    name:"Manila Part-Time Job Finder"});
}

function sha256(s) {
  return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,s,Utilities.Charset.UTF_8)
    .map(b=>("0"+((b+256)%256).toString(16)).slice(-2)).join("");
}
function esc(s) {
  return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;")
    .replace(/"/g,"&quot;").replace(/'/g,"&#39;");
}
function output(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}
