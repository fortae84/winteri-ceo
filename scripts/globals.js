// 인라인 <script> 에서 window 속성이 되는 이름을 뽑는다.
// 함수 밖의 function 선언과 var 선언만 (let·const·class 는 window 속성을 만들지 않는다).
// 사용: node globals.js <ts 경로> < 스크립트   → 한 줄에 하나씩 이름 출력
const ts = require(process.argv[2]);
const src = require("fs").readFileSync(0, "utf8");
const sf = ts.createSourceFile("x.js", src, ts.ScriptTarget.Latest, true, ts.ScriptKind.JS);
const out = new Set();
const isFn = (n) => ts.isFunctionDeclaration(n) || ts.isFunctionExpression(n) ||
  ts.isArrowFunction(n) || ts.isMethodDeclaration(n) || ts.isConstructorDeclaration(n) ||
  ts.isGetAccessor(n) || ts.isSetAccessor(n) || ts.isClassDeclaration(n) || ts.isClassExpression(n);
function walk(n) {
  if (ts.isFunctionDeclaration(n) && n.name) out.add(n.name.text);
  if (ts.isVariableStatement(n) && !(n.declarationList.flags & ts.NodeFlags.BlockScoped))
    for (const d of n.declarationList.declarations) if (ts.isIdentifier(d.name)) out.add(d.name.text);
  if (ts.isForStatement(n) || ts.isForInStatement(n) || ts.isForOfStatement(n)) {
    const i = n.initializer;
    if (i && ts.isVariableDeclarationList(i) && !(i.flags & ts.NodeFlags.BlockScoped))
      for (const d of i.declarations) if (ts.isIdentifier(d.name)) out.add(d.name.text);
  }
  if (isFn(n)) return;            // 함수 안은 window 와 무관
  ts.forEachChild(n, walk);
}
ts.forEachChild(sf, walk);
for (const x of out) console.log(x);
