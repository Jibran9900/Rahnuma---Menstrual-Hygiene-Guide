// Made-up sample users for the demo page (tools/build_dashboard.py --demo). Seeded: same numbers on every load.
const TOPICS = [["Period pain", 14], ["Normal period", 10], ["When to change a pad", 8], ["Food in pregnancy", 8], ["Nausea", 6], ["Bathing on your period", 6], ["Breastfeeding", 6], ["Pregnancy check ups", 5], ["Back pain, swollen feet", 4], ["Bleeding after birth", 4], ["Feeling low", 3], ["Hospital bag", 3], ["First period", 3], ["The forty days", 2]];
let seed = 20261207; const rnd = () => (seed = (seed*1664525 + 1013904223) >>> 0) / 4294967296;
const pick = w => { let r = rnd()*w.reduce((a,b)=>a+b[1],0); for (const [k,v] of w) { if ((r -= v) < 0) return k; } return w[0][0]; };
const DW = [["Karachi",22],["Hyderabad",14],["Thatta",9],["Sujawal",5],["Badin",6],["Larkana",5],["Sukkur",5],["Mirpurkhas",4],["Tharparkar",4],["Jamshoro",3],["Matiari",2],["Tando Allahyar",2],["Sanghar",3],["Shaheed Benazirabad",3],["Dadu",3],["Khairpur",3],["Umerkot",2],["Ghotki",1.5],["Jacobabad",1.5],["Lahore",5],["Rawalpindi",2],["Islamabad",2.5],["Multan",2],["Faisalabad",2],["Bahawalpur",1],["Quetta",2],["Hub",1],["Peshawar",2],["Mardan",0.8],["Muzaffarabad",0.5],["Gilgit",0.3],["Not given",4]];
const SINDH = new Set(Object.keys(PLACES).filter(k => PLACES[k][2]==="Sindh"));
const STAGES = [["Tracking periods",38],["Pregnant",20],["New mother (first 40 days)",9],["Mother",12],["General",17],["Community agent",4]];
const users = [], visits = [], events = [];
for (let i = 0; i < 1460; i++) {
  const abroad = rnd() < 0.07;
  const country = abroad ? pick([["AE",40],["SA",30],["GB",12],["QA",8],["OM",5],["US",3],["CA",2]]) : "PK";
  const district = abroad ? (rnd()<0.6 ? "Not given" : pick(DW)) : pick(DW);
  const joinedAgo = Math.floor(120 * Math.pow(rnd(), 0.75));
  const stage = pick(STAGES);
  const lang = SINDH.has(district) && rnd()<0.35 ? "Sindhi" : pick([["Roman Urdu",55],["Urdu",33],["English",7],["Sindhi",5]]);
  const keen = rnd();
  const code = Array.from({length:8}, () => "0123456789ABCDEF"[Math.floor(rnd()*16)]).join("");
  const u = {code, district, province: PLACES[district] ? PLACES[district][2] : "", country, lang, stage, joined: dayN(joinedAgo),
    days:0, msgs:0, last:joinedAgo, answers:0, danger:0, orders:0, bachat: stage!=="General" && rnd()<0.22 ? pick([["Birth",3],["Buffer",2],["School",1],["Pads",1]]) : "",
    saved:0, private: rnd()<0.12};
  for (let a = joinedAgo; a >= 0; a--) {
    const p = a===joinedAgo ? 1 : (0.008 + keen*keen*keen*0.3) * (a < 7 ? 1.1 : 1);
    if (rnd() < p) { const m = 1 + Math.floor(rnd()*rnd()*14); visits.push([i, a, m]); u.days++; u.msgs += m; u.last = a;
      if (rnd()<0.55) { u.answers++; events.push([i, a, "answer", pick(TOPICS)]); }
      if (rnd()<0.012 && stage!=="General") { u.danger++; events.push([i, a, "danger", ""]); }
      if (rnd()<0.02) u.orders++; }
  }
  if (u.bachat) u.saved = 500 * Math.floor(rnd()*u.days*1.5);
  users.push(u);
}

start(__MAP__, users, visits, events);
