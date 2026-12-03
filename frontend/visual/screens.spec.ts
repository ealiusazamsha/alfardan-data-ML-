import {test,expect} from '@playwright/test';
import {readFileSync} from 'node:fs';
const screens=JSON.parse(readFileSync(new URL('../src/screens.json',import.meta.url),'utf8')) as {id:string;title:string}[];
for(const s of screens){
 test(s.id+' reference route and themes',async({page},info)=>{
  const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto('/#/'+s.id);
  await expect(page.getByRole('heading',{level:1})).toHaveText(s.id+' — '+s.title);
  await expect(page.locator('.workspace')).toBeVisible();
  await page.screenshot({path:info.outputPath(s.id+'-auto.png'),fullPage:true,animations:'disabled'});
  const before=await page.locator('.workspace').evaluate(el=>el.classList.contains('night')?'night':'day');
  await page.getByRole('button',{name:'Switch day or night mode'}).click();
  const after=before==='night'?'day':'night';
  await expect(page.locator('.workspace')).toHaveClass(new RegExp('\\b'+after+'\\b'));
  await page.screenshot({path:info.outputPath(s.id+'-'+after+'.png'),fullPage:true,animations:'disabled'});
  await page.reload();
  await expect(page.locator('.workspace')).toHaveClass(new RegExp('\\b'+after+'\\b'));
  expect(errors).toEqual([]);
 });
}
test('navigation search and local detail',async({page})=>{
 await page.goto('/#/S01');
 await page.getByRole('textbox',{name:'Search navigation'}).fill('S06');
 await page.getByRole('link',{name:'S06 · Sales Intelligence'}).click();
 await expect(page.getByRole('heading',{level:1})).toContainText('S06');
 await page.getByRole('button',{name:'Open leads',exact:true}).click();
 await expect(page.getByRole('dialog')).toBeVisible();
 await page.keyboard.press('Escape');
 await expect(page.getByRole('dialog')).toHaveCount(0);
});

test('registered route and contextual workflow',async({page})=>{await page.goto('/#/automotive/sales-intelligence');await expect(page.getByRole('heading',{level:1})).toContainText('S06');await page.getByRole('textbox',{name:'Filter demo table rows'}).fill('Qualified');await page.getByRole('button',{name:'Generate contextual report → S37'}).click();await page.getByRole('link',{name:'Preview destination'}).click();await expect(page.getByRole('heading',{level:1})).toContainText('S37');await expect(page.getByText('Incoming demo context')).toBeVisible();await expect(page.getByText('Snapshot: DEMO-2026-11 · Filter: Qualified')).toBeVisible();});
