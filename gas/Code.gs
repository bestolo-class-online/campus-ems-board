/**
 * Google Apps Script 定時觸發器（選用）
 * 用途：約每 30 分鐘觸發一次 GitHub Actions，彌補 GitHub 內建 cron 常延遲的問題。
 *
 * 使用步驟：
 * 1. 前往 GitHub → Settings → Developer settings → Personal access tokens → Fine-grained tokens
 *    建立一把只授權此儲存庫、Actions 權限為 Read and write 的金鑰。
 * 2. 前往 https://script.google.com 新增專案，貼上本檔案內容，並確認 REPO 與 WORKFLOW 名稱。
 * 3. 在 Apps Script 左側「專案設定 → 指令碼屬性」新增：
 *      名稱：GITHUB_TOKEN
 *      值：你的 Fine-grained token
 * 4. 回到編輯器執行 setup() 一次並完成授權，之後即會約每 30 分鐘自動觸發更新。
 */

var REPO = 'bestolo-class-online/campus-ems-board';
var WORKFLOW = 'ems-monitor.yml';
var BRANCH = 'main';

function triggerWorkflow() {
  var token = PropertiesService.getScriptProperties().getProperty('GITHUB_TOKEN');
  if (!token) {
    throw new Error('請先於「指令碼屬性」設定 GITHUB_TOKEN');
  }

  var url = 'https://api.github.com/repos/' + REPO + '/actions/workflows/' + WORKFLOW + '/dispatches';
  var res = UrlFetchApp.fetch(url, {
    method: 'post',
    contentType: 'application/json',
    headers: {
      Authorization: 'Bearer ' + token,
      Accept: 'application/vnd.github+json',
    },
    payload: JSON.stringify({
      ref: BRANCH,
      inputs: { mode: 'auto' },
    }),
    muteHttpExceptions: true,
  });

  var code = res.getResponseCode();
  if (code !== 204) {
    throw new Error('觸發失敗 HTTP ' + code + '：' + res.getContentText());
  }
  Logger.log('已成功觸發 ' + REPO + ' / ' + WORKFLOW);
}

function setup() {
  // 先清除舊觸發器，避免重複排程
  var triggers = ScriptApp.getProjectTriggers();
  for (var i = 0; i < triggers.length; i++) {
    if (triggers[i].getHandlerFunction() === 'triggerWorkflow') {
      ScriptApp.deleteTrigger(triggers[i]);
    }
  }
  ScriptApp.newTrigger('triggerWorkflow').timeBased().everyMinutes(30).create();
  Logger.log('已建立每 30 分鐘執行一次的觸發器');
}
