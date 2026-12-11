// boundary-explore: observe Tuya API plaintext + send requests through the app's own Business/ApiParams
// Commands: JSON array written to CMD (app files dir) -> [{label, api, v, gid?, post:{...}, session?:true}]
var DELAY = (typeof MS_DELAY!=="undefined")?MS_DELAY:15000;
var CMD = '/data/data/com.tuya.smart/files/mlens_probe.json';
var FULL = /matter|group|location|member|share|sharing|device\.reset|home|dev\.list|device\.list|noc|acl/i;
var LABEL = '';
function logit(tag, p, r){
  try {
    var api = ''+p.getApiName(), v = p.getApiVersion();
    var full = FULL.test(api) || LABEL !== '';
    var pd = ''+p.getPostDataString();
    var rs = ''+r;
    console.log('\n=== '+new Date().toISOString()+' '+api+' v'+v+' gid='+p.getGid()+' ['+tag+']'+(LABEL?' PROBE='+LABEL:'')+'\n>> '+(full?pd:pd.substring(0,200))+'\n<< '+(full?rs.substring(0,30000):rs.substring(0,200)));
  } catch(e){ console.log('log err '+e); }
}
function runCmds(txt){
  Java.perform(function(){
    var ApiParams = Java.use('com.thingclips.smart.android.base.ApiParams');
    var Business = Java.use('com.thingclips.smart.android.network.Business');
    var JSON_ = Java.use('com.alibaba.fastjson.JSON');
    var StringC = Java.use('java.lang.String').class;
    var cmds = JSON.parse(txt);
    cmds.forEach(function(c){
      LABEL = c.label || c.api;
      if (c.eval) { console.log('\n### EVAL '+LABEL); try { console.log('### EVALRES '+LABEL+' '+eval(c.eval)); } catch(e){ console.log('### ERROR '+LABEL+' '+e+'\n'+e.stack); } LABEL=''; return; }
      console.log('\n### PROBE '+LABEL+' '+new Date().toISOString()+' '+JSON.stringify(c));
      try {
        var p = ApiParams.$new(c.api, c.v);
        p.setSessionRequire(c.session === undefined ? true : c.session);
        if (c.gid !== undefined) p.setGid(Java.use('java.lang.Long').parseLong(''+c.gid));
        if (c.post) {
          var jo = JSON_.parseObject(c.postRaw || JSON.stringify(c.post));
          var it = jo.keySet().iterator();
          while (it.hasNext()) { var k = it.next(); p.putPostData(k, jo.get(k)); }
        }
        var b = Business.$new();
        var res = b.syncRequest(p, StringC);
        var br = res.getBizResponse();
        if (br) console.log('### RESULT '+LABEL+' success='+br.isSuccess()+' code='+br.getErrorCode()+' msg='+br.getErrorMsg()+' result='+(''+br.getResult()).substring(0,30000));
        else console.log('### RESULT '+LABEL+' no bizResponse; bizResult='+res.getBizResult());
      } catch(e){ console.log('### ERROR '+LABEL+' '+e+'\n'+e.stack); }
      LABEL = '';
    });
  });
}
function poll(){
  try {
    var f = new File(CMD, 'r'); var txt = f.readText ? f.readText() : null; f.close();
    if (txt === null) txt = File.readAllText(CMD);
  } catch(e){ return; }
  try { File.writeAllText(CMD + '.done', txt); } catch(e){}
  var unlink = new NativeFunction(Module.findGlobalExportByName('unlink'), 'int', ['pointer']);
  unlink(Memory.allocUtf8String(CMD));
  try { runCmds(txt); } catch(e){ console.log('### RUN ERR '+e); }
}
function hook(){
 Java.perform(function(){
  ['com.thingclips.smart.android.network.Business','com.thingclips.smart.android.network.highway.HighwayBusiness','com.thingclips.smart.android.network.fusion.FusionBusiness','com.thingclips.smart.android.network.manager.TokenRefreshManager'].forEach(function(cn){
   try {
    var C = Java.use(cn);
    C.decryptResponse.implementation = function(p, s, l){ var r = this.decryptResponse(p, s, l); logit(cn.split('.').pop(), p, r); return r; };
   } catch(e){ console.log('hook fail '+cn+' '+e); }
  });
  console.log('hooks set '+Process.id);
 });
 setInterval(poll, 2000);
}
console.log('loaded '+Process.id);
setTimeout(hook, DELAY);
