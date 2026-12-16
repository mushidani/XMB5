// GPL-3.0-or-later. Offline integration test of the public layout and real UI code.
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const base = path.resolve(__dirname, '../..');
const examplePath = path.join(base, 'examples/ps3-dashboard/PS5XMB_columns.json');
const source = fs.readFileSync(path.join(base, 'theme/theme_harness.js'), 'utf8')
  .replace("eval(fs.readFileSync(process.argv[2], 'utf8'));",
    "globalThis.__ps5xmbHarness=true;\neval(fs.readFileSync(process.argv[2], 'utf8'));");
const suite = `
(async function () {
  const assert = require('assert');
  const example = JSON.parse(fs.readFileSync(examplePath, 'utf8'));
  assert.equal(example.length, 2);
  example.forEach(c => {
    assert.deepEqual(Object.keys(c).sort(), ['icon','id','ids','name']);
    assert.deepEqual(c.ids, [], 'portable example contains no installed-title memberships');
  });
  assert.deepEqual(example.map(c=>c.id), ['ps3_store','ps3_friends']);
  assert.deepEqual(example.map(c=>c.icon), ['xmbweb_playstation_store','xmbweb_xmb_icon_007']);
  const test = globalThis.__ps5xmbTest;
  assert(test, 'real application registered its host test interface');
  const category = id => { const at=test.state.cats.findIndex(c=>c.id===id); assert(at>=0,id); return at; };
  const browserId=test.browserTitleId();
  const titles=[{id:'TEST00001',experienceName:'Example Game'}, {id:'TEST00002',experienceName:'Example Store'},
    {id:browserId,experienceName:'Example Browser'}];
  test.seedGames(titles, {});
  test.seedTitleLinks({[browserId]:'test-browser:open'});
  test.activateForTest(); test.state.introState='done';
  test.state.folders=[{id:'example_collection',name:'Collection',ids:['TEST00001']}];
  test.state.foldersVer++;
  test.state.category=test.gameCat();
  test.state.cursor[test.gameCat()]=test.items().findIndex(i=>i.fid==='example_collection');
  test.select();
  assert.equal(test.selected().id,'TEST00001');
  const foldersBefore=JSON.stringify(test.state.folders);
  const stackBefore=test.state.webStack;
  const calls=[], timers=[];
  // All requests, timers and app callbacks remain in this Node fixture.
  globalThis.fetch=(url, options={})=>{
    calls.push({url:String(url),options});
    return Promise.resolve({ok:true,text:()=>Promise.resolve(
      String(url).endsWith('/xmb-columns') && options.method==='GET' ? JSON.stringify(example) : '')});
  };
  globalThis.setTimeout=(cb,delay)=>{timers.push({cb,delay});return timers.length;};
  globalThis.clearTimeout=()=>{};
  test.state.foldersAsked=true; test.state.catsAsked=true; test.state.orderAsked=true;
  test.state.active=false;
  test.state.mounted=true; test.state.visible=true; test.state.fullProbe=true;
  test.state.fullViewLaidOut=true; test.state.fullCatLaidOut=true; test.state.fullItemLaidOut=true;
  test.tryCommit();
  assert(timers.some(t=>t.delay===0), 'normal activation schedules its configuration load');
  timers.find(t=>t.delay===0).cb();
  await new Promise(setImmediate);
  test.state.introState='done';
  assert(calls.some(c=>c.url.endsWith('/xmb-columns') && c.options.method==='GET'));
  assert.deepEqual(test.state.columns.map(c=>({id:c.id,name:c.name,icon:c.icon,ids:c.ids})),example,
    'actual configuration loader accepts the exported standard schema');
  assert.deepEqual(test.nativeModel().cats.map(c=>c.id),
    ['user','settings','photo','music','video','game','network','col_ps3_store','col_ps3_friends']);
  assert.equal(test.state.category,test.gameCat());
  assert.strictEqual(test.state.webStack,stackBefore);
  assert.equal(test.selected().id,'TEST00001','loading columns retains the open folder selection');
  assert.equal(JSON.stringify(test.state.folders),foldersBefore);
  test.back(); assert.equal(test.selected().fid,'example_collection');
  let launches=0; test.state.onLaunch=()=>{launches++;};
  for (const c of example) {
    test.state.category=category('col_'+c.id);
    assert.equal(test.nativeModel().cats[test.state.category].asset,c.icon);
    assert.equal(test.selected().name,'Nothing here yet.');
    assert.equal(test.selected().iconAsset,c.icon); assert(!test.selected().subtitle);
    test.select();
    assert.equal(test.state.category,category('col_'+c.id)); assert.equal(test.state.webStack.length,0);
  }
  assert.equal(launches,0,'empty sections cannot launch an app');
  test.move('right'); assert.equal(test.state.category,category('col_ps3_friends'),'Friends is the final section');
  test.state.category=category('network');
  assert.equal(test.selected().name,'Internet Browser');
  assert.equal(test.selected().id,browserId); assert.equal(test.selected().kind,'browser');
  test.seedTitleLinks({});
  assert.equal(test.selected().kind,'none','browser remains guarded when its captured link is absent');
  // Exercise the existing app action; only the chosen synthetic app moves.
  test.state.category=test.gameCat();
  test.state.cursor[test.gameCat()]=test.items().findIndex(i=>i.id==='TEST00002');
  test.options();
  test.state.optionsCursor=test.nativeModel().opt[0].items.findIndex(i=>i.n==='Move to Column');
  assert(test.state.optionsCursor>=0); test.move('right');
  test.state.optionsSub.cursor=test.nativeModel().opt[1].items.findIndex(i=>i.n==='PlayStation Store');
  assert(test.state.optionsSub.cursor>=0); test.select();
  assert(!test.items().some(i=>i.id==='TEST00002'));
  test.state.optionsOpen=false; test.state.optionsSub=null;
  test.state.category=category('col_ps3_store');
  assert.equal(test.selected().id,'TEST00002');
  assert.equal(JSON.stringify(test.state.folders),foldersBefore,'moving a separate app preserves Game folders');
  assert.deepEqual(test.state.columns.find(c=>c.id==='ps3_friends').ids,[]);
  assert.equal(fs.readFileSync(examplePath,'utf8'),exampleText,'test does not modify the example');
  process.stdout.write('PASS: optional PS3 dashboard layout, real config loader, category order/icons, browser guard, empty states, folder selection and Move to Column\\n');
})()
`;
const ctx = {
  require, examplePath, exampleText:fs.readFileSync(examplePath,'utf8'),
  process:{argv:['node','test',path.join(base,'theme/theme.js')],
    env:{...process.env,THEME_APP:'home',HARNESS_HOOKS:'1',HARNESS_ANIM:'1'},
    stdout:{write:s=>{if(String(s).startsWith('PASS:')) process.stdout.write(s);}}},
  module, console:{log(){},error:console.error}, Buffer,
  setTimeout,clearTimeout,setInterval,clearInterval,setImmediate
};
Promise.resolve(vm.runInNewContext(source+'\n'+suite,ctx,{filename:'ps3-dashboard-layout-harness.js',timeout:10000}))
  .catch(error=>{console.error(error);process.exitCode=1;});
