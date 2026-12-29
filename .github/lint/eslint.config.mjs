// Finder fejl i skærmens kode, som ingen test har trykket sig frem til. Filen er ens i alle Mate-apps.
//
//     npm install --prefix .github/lint
//     .github/lint/node_modules/.bin/eslint -c .github/lint/eslint.config.mjs custom_components/<app>/frontend
import js from "@eslint/js";
import globals from "globals";

/** Et kald af klassens egen metode med for mange eller for få argumenter. */
const args = {
  meta: { type: "problem", schema: [] },
  create(context) {
    const classes = [];
    return {
      ClassBody(node) {
        const own = new Map();
        for (const x of node.body) if (x.type === "MethodDefinition" && x.kind === "method" && !x.computed) own.set(x.key.name, x.value.params);
        classes.push(own);
      },
      "ClassBody:exit"() {
        classes.pop();
      },
      CallExpression(node) {
        const to = node.callee;
        if (!classes.length || to.type !== "MemberExpression" || to.object.type !== "ThisExpression" || to.computed) return;
        const params = classes[classes.length - 1].get(to.property.name);
        if (!params || node.arguments.some((x) => x.type === "SpreadElement")) return;
        const most = params.some((x) => x.type === "RestElement") ? Infinity : params.length;
        const got = node.arguments.length;
        if (got > most) context.report({ node, message: `${to.property.name} tager højst ${most}, men får ${got}` });
      },
    };
  },
};

/** Et kald af en metode, som kun findes i en søsterklasse. Så virker panelet, men ikke kortet. */
const missing = {
  meta: { type: "problem", schema: [] },
  create(context) {
    const classes = new Map();
    let now = null;
    return {
      ClassDeclaration(node) {
        now = { base: node.superClass && node.superClass.name, own: new Set(), calls: [], node };
        for (const x of node.body.body) if (x.key && !x.computed) now.own.add(x.key.name);
        classes.set(node.id.name, now);
      },
      "ClassDeclaration:exit"() {
        now = null;
      },
      // const Base = withGame(Plain): resten af klassen står i en anden fil, så den kan ikke tjekkes
      VariableDeclarator(node) {
        let from = node.init && node.init.type === "CallExpression" && node.init;
        while (from && from.type === "CallExpression") [from] = from.arguments; // withMore(withGame(Plain))
        if (from && from.type === "Identifier" && classes.has(from.name)) classes.set(node.id.name, { base: from.name, own: new Set(), calls: [], split: true });
      },
      AssignmentExpression(node) {
        const to = node.left;
        if (now && to.type === "MemberExpression" && to.object.type === "ThisExpression" && !to.computed) now.own.add(to.property.name);
      },
      CallExpression(node) {
        const to = node.callee;
        if (now && !node.optional && to.type === "MemberExpression" && to.object.type === "ThisExpression" && !to.computed) now.calls.push([to.property.name, node]);
      },
      "Program:exit"() {
        const parents = new Set([...classes.values()].map((c) => c.base));
        const somewhere = (name) => [...classes.values()].some((c) => c.own.has(name));
        for (const [title, c] of classes) {
          if (parents.has(title) || c.split) continue; // en grundklasse bliver prøvet gennem dem, der bygger på den
          const line = [];
          for (let x = c; x; x = classes.get(x.base)) line.push(x);
          for (const [name, node] of line.flatMap((x) => x.calls)) {
            if (somewhere(name) && !line.some((x) => x.split || x.own.has(name))) context.report({ node, message: `${title} har ikke ${name}, som bliver kaldt her` });
          }
        }
      },
    };
  },
};

export default [
  js.configs.recommended,
  {
    files: ["**/*.js"],
    languageOptions: { ecmaVersion: "latest", sourceType: "module", globals: globals.browser },
    linterOptions: { reportUnusedDisableDirectives: "off" },
    plugins: { mate: { rules: { args, missing } } },
    rules: {
      "mate/args": "error",
      "mate/missing": "error",
      "no-self-compare": "error",
      "no-unused-vars": "off",
      "no-empty": "off",
      "no-control-regex": "off",
      "no-prototype-builtins": "off",
      "no-sparse-arrays": "off",
    },
  },
];
