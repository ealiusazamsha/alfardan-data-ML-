import {defineConfig} from 'vite';
import react from '@vitejs/plugin-react';
const proxy = {'/api/enterprise': {target: 'http://127.0.0.1:8002', changeOrigin: true},'/api': {target: 'http://127.0.0.1:8000', changeOrigin: true}};
export default defineConfig({plugins:[react()],build:{rollupOptions:{input:{main:'index.html',dataPreview:'data-preview.html'}}},server:{host:'127.0.0.1',port:3000,strictPort:true,proxy},preview:{host:'127.0.0.1',port:3000,strictPort:true,proxy}});
