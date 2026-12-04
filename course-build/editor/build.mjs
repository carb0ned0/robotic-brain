// Bundles entry.js into ../vendor/cm6.js (one IIFE, minified). Run: npm install && npm run build
import {build} from 'esbuild';
await build({entryPoints: ['entry.js'], bundle: true, minify: true, format: 'iife', target: ['es2019'], outfile: '../vendor/cm6.js', legalComments: 'none'});
console.log('wrote ../vendor/cm6.js');
