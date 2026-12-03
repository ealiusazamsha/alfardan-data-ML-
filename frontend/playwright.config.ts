import {defineConfig} from '@playwright/test';
export default defineConfig({testDir:'./visual',timeout:30000,workers:2,use:{baseURL:'http://127.0.0.1:3000',viewport:{width:1920,height:1080},deviceScaleFactor:1,trace:'retain-on-failure'},webServer:{command:'npm run dev',url:'http://127.0.0.1:3000',reuseExistingServer:false},reporter:[['list'],['html',{open:'never'}]]});
