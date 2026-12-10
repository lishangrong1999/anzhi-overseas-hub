import React, { useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";

const KEY = "anzhi-social-hub:onboarding:v1";
const platforms = {
  tiktok: { name: "TikTok", task: "完成首次关键词视频采集", target: "collections", hint: "登录 TikTok 账号后，输入 1 个关键词做小规模视频与评论采集，再按需开启媒体下载与 AI 拆解。" },
  instagram: { name: "Instagram", task: "下载帖子或采集话题", target: "share-download", hint: "登录 Instagram 账号后，粘贴 /p/ 或 /reel/ 链接到链接下载保存原图、轮播或视频，也可在关键词采集中搜索 #话题。" },
  twitter: { name: "Twitter", task: "下载推文原片或实时搜索采集", target: "share-download", hint: "绑定海外代理并登录 X (Twitter) 账号后，粘贴 x.com/.../status/... 或 t.co 短链下载最高清视频与原图，或进行关键词采集与主页监控。" },
  facebook: { name: "Facebook", task: "下载帖子视频或追踪主页/群组动态", target: "share-download", hint: "绑定海外代理并登录 Facebook 账号后，粘贴帖子/Reel/Watch 链接下载原片，也可进行关键词采集与主页/群组监控。" },
  youtube: { name: "YouTube", task: "下载高清视频或频道监控", target: "share-download", hint: "绑定海外代理并登录 YouTube (Google) 账号后，粘贴 watch/shorts/youtu.be 链接即可无损下载，也可进行关键词采集、频道监控与 Studio 发布。" },
};

function savedState() {
  try {
    const data = JSON.parse(localStorage.getItem(KEY) || "{}");
    return data && typeof data === "object" ? data : {};
  } catch { return {}; }
}

export function Onboarding({ platform }) {
  const [saved, setSaved] = useState(savedState);
  const [open, setOpen] = useState(false);
  const [selected, setSelected] = useState(platforms[platform] ? platform : "tiktok");
  const [step, setStep] = useState(0);
  const current = platforms[selected];
  function persist(next) {
    setSaved(next);
    try { localStorage.setItem(KEY, JSON.stringify(next)); } catch { /* private mode remains usable */ }
  }
  function changeOpen(value) {
    setOpen(value);
    if (!value) persist({ ...saved, seen: true });
  }
  function navigate(target) {
    const bridge = window.CreatorHubBridge;
    bridge.selectPlatform(selected);
    changeOpen(false);
    bridge.navigate(target, true);
  }
  return <Dialog.Root open={open} onOpenChange={changeOpen}>
    <Dialog.Trigger asChild><button type="button" className="ghost" onClick={() => { setSelected(platforms[platform] ? platform : "tiktok"); setStep(0); }}>使用向导</button></Dialog.Trigger>
    <Dialog.Portal>
      <Dialog.Overlay className="wb-sheet-overlay" />
      <Dialog.Content className="wb-onboarding">
        <div className="wb-onboarding-head"><span>安之 AI 海外社媒工作台 / QUICK START</span><Dialog.Close asChild><button className="ghost sm" aria-label="关闭使用向导">关闭</button></Dialog.Close></div>
        <Dialog.Title>三步开启海外社媒监控与情报采集</Dialog.Title>
        <Dialog.Description>先选海外平台、绑定代理并登录账号，再运行首个监控或采集任务。不会自动发布任何内容。</Dialog.Description>
        <ol className="wb-onboarding-steps" aria-label="上手步骤">{["选择海外平台", "配置代理与登录", "启动首个任务"].map((label, i) => <li key={label}><button className="ghost" aria-current={step === i ? "step" : undefined} onClick={() => setStep(i)}>{i + 1}. {label}</button></li>)}</ol>
        {step === 0 && <div><h3>你想先从哪个海外平台开始？</h3><div className="wb-onboarding-platforms">{Object.entries(platforms).map(([key, value]) => <button key={key} className="ghost" aria-pressed={selected === key} onClick={() => setSelected(key)}><b>{value.name}</b><span>{value.task}</span></button>)}</div><p>支持 TikTok、Instagram、Twitter (X)、Facebook、YouTube 五大海外平台，每账号独立浏览器环境与代理隔离。</p></div>}
        {step === 1 && <div><h3>登录你的 {current.name} 账号</h3><ol><li>点击下方按钮，进入账号矩阵并配置境外代理。</li><li>点击页面上方的网页登录或 Cookie 导入按钮完成登录。</li><li>检测登录态正常后，即可开展主页监控、关键词采集与文案 AI 拆解。</li></ol><button type="button" onClick={() => navigate("accounts")}>前往 {current.name} 账号页</button></div>}
        {step === 2 && <div><h3>{current.task}</h3><p>{current.hint}</p><button type="button" onClick={() => navigate(current.target)}>前往操作页面</button><p><label className="wb-onboarding-check"><input type="checkbox" checked={saved.completed?.[selected] === true} onChange={e => persist({ ...saved, completed: { ...saved.completed, [selected]: e.target.checked } })} />我已验证流程，标记此平台就绪</label></p></div>}
        <div className="wb-onboarding-footer"><button className="ghost" disabled={step === 0} onClick={() => setStep(step - 1)}>上一步</button>{step < 2 ? <button onClick={() => setStep(step + 1)}>下一步</button> : <button onClick={() => changeOpen(false)}>进入工作台</button>}</div>
      </Dialog.Content>
    </Dialog.Portal>
  </Dialog.Root>;
}
