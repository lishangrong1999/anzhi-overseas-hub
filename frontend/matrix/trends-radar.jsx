import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Icon } from "../ui/primitives";
import { matrixApi, matrixToast, fmtCount } from "./constants";

const thumbUrl = raw => (raw ? `/api/trends/thumb?url=${encodeURIComponent(raw)}` : "");

const fmtDuration = sec => {
  const n = Math.max(0, Math.round(Number(sec || 0)));
  if (!n) return "";
  const m = Math.floor(n / 60);
  const s = n % 60;
  return `${m}:${String(s).padStart(2, "0")}`;
};

const fmtTime = iso => {
  if (!iso) return "";
  try {
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return "";
    const p = x => String(x).padStart(2, "0");
    return `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
  } catch {
    return "";
  }
};

export function TrendsRadar({ ctx }) {
  const bridge = window.CreatorHubBridge;
  const active = ctx?.tab === "trends";

  const [board, setBoard] = useState("tiktok"); // tiktok | instagram | google
  const [meta, setMeta] = useState({
    tiktok_categories: [
      { id: 120, label: "全部热门", en: "All" },
      { id: 102, label: "美妆护肤", en: "Beauty Care" },
      { id: 109, label: "穿搭时尚", en: "Outfit" },
      { id: 118, label: "科技数码", en: "Technology" },
      { id: 115, label: "汽车出行", en: "Cars" },
      { id: 111, label: "美食烹饪", en: "Food" },
      { id: 117, label: "健身健康", en: "Fitness & Health" },
    ],
    regions: [
      { code: "US", label: "美国 (US)" },
      { code: "GB", label: "英国 (UK)" },
      { code: "JP", label: "日本 (JP)" },
      { code: "KR", label: "韩国 (KR)" },
      { code: "SG", label: "新加坡 (SG)" },
    ],
    instagram_presets: [
      { tag: "reels", label: "Reels 热门" },
      { tag: "viral", label: "全站爆款" },
      { tag: "beauty", label: "美妆护肤" },
      { tag: "fashion", label: "时尚穿搭" },
      { tag: "fitness", label: "运动健身" },
      { tag: "tech", label: "科技数码" },
      { tag: "cars", label: "汽车改装" },
      { tag: "ugc", label: "UGC 种草" },
    ],
    accounts: { tiktok: [], instagram: [] },
  });

  // TikTok filter state
  const [tkCat, setTkCat] = useState(120);
  const [tkRegion, setTkRegion] = useState("US");
  const [tkSort, setTkSort] = useState("play");
  const [tkAccountId, setTkAccountId] = useState("");
  const [tkData, setTkData] = useState(null);
  const [tkLoading, setTkLoading] = useState(false);

  // Instagram filter state
  const [igTag, setIgTag] = useState("reels");
  const [igInput, setIgInput] = useState("reels");
  const [igTab, setIgTab] = useState("top");
  const [igSort, setIgSort] = useState("like");
  const [igAccountId, setIgAccountId] = useState("");
  const [igData, setIgData] = useState(null);
  const [igLoading, setIgLoading] = useState(false);

  // Google Trends filter state
  const [gtGeo, setGtGeo] = useState("US");
  const [gtData, setGtData] = useState(null);
  const [gtLoading, setGtLoading] = useState(false);

  const metaLoadedRef = useRef(false);

  // Sync default board when user switches top platform bar to TikTok / Instagram
  useEffect(() => {
    if (!ctx?.globalMode) {
      if (ctx?.platform === "instagram") setBoard("instagram");
      else if (ctx?.platform === "tiktok") setBoard("tiktok");
    }
  }, [ctx?.platform, ctx?.globalMode]);

  const loadMeta = useCallback(async () => {
    try {
      const res = await matrixApi("/api/trends/meta");
      if (res && typeof res === "object") {
        setMeta(prev => ({ ...prev, ...res }));
        metaLoadedRef.current = true;
      }
    } catch {
      /* keep fallback meta */
    }
  }, []);

  const loadTikTok = useCallback(async (force = false) => {
    setTkLoading(true);
    try {
      const qs = new URLSearchParams({
        category_type: String(tkCat),
        region: tkRegion,
        count: "24",
        sort_by: tkSort,
        force: force ? "true" : "false",
      });
      if (tkAccountId) qs.set("account_id", tkAccountId);
      const res = await matrixApi(`/api/trends/tiktok?${qs.toString()}`);
      setTkData(res);
    } catch (err) {
      setTkData({ ok: false, items: [], hot_hashtags: [], hot_music: [], message: err.message });
    } finally {
      setTkLoading(false);
    }
  }, [tkCat, tkRegion, tkSort, tkAccountId]);

  const loadInstagram = useCallback(async (force = false, overrideTag = null) => {
    setIgLoading(true);
    try {
      const targetTag = (overrideTag ?? igTag) || "reels";
      const qs = new URLSearchParams({
        hashtag: targetTag,
        tab: igTab,
        limit: "24",
        sort_by: igSort,
        force: force ? "true" : "false",
      });
      if (igAccountId) qs.set("account_id", igAccountId);
      const res = await matrixApi(`/api/trends/instagram?${qs.toString()}`);
      setIgData(res);
    } catch (err) {
      setIgData({ ok: false, items: [], hot_hashtags: [], message: err.message });
    } finally {
      setIgLoading(false);
    }
  }, [igTag, igTab, igSort, igAccountId]);

  const loadGoogle = useCallback(async (force = false) => {
    setGtLoading(true);
    try {
      const qs = new URLSearchParams({ geo: gtGeo, force: force ? "true" : "false" });
      const res = await matrixApi(`/api/trends/google?${qs.toString()}`);
      setGtData(res);
    } catch (err) {
      setGtData({ ok: false, items: [], message: err.message });
    } finally {
      setGtLoading(false);
    }
  }, [gtGeo]);

  useEffect(() => {
    if (!active) return;
    if (!metaLoadedRef.current) loadMeta();
  }, [active, loadMeta]);

  useEffect(() => {
    if (!active) return;
    if (board === "tiktok") loadTikTok(false);
    else if (board === "instagram") loadInstagram(false);
    else if (board === "google") loadGoogle(false);
  }, [active, board, loadTikTok, loadInstagram, loadGoogle]);

  useEffect(() => {
    const onRefresh = () => {
      if (!active) return;
      loadMeta();
      if (board === "tiktok") loadTikTok(true);
      else if (board === "instagram") loadInstagram(true);
      else if (board === "google") loadGoogle(true);
    };
    window.addEventListener("creatorhub:trends:refresh", onRefresh);
    return () => window.removeEventListener("creatorhub:trends:refresh", onRefresh);
  }, [active, board, loadMeta, loadTikTok, loadInstagram, loadGoogle]);

  // One-click workflow actions into existing workbench views
  const jumpToShareDownload = url => {
    if (!url) return;
    bridge?.navigate?.("share-download", true);
    setTimeout(() => {
      const input = document.getElementById("sd-text");
      if (input) {
        input.value = url;
        input.dispatchEvent(new Event("input", { bubbles: true }));
        input.focus();
      }
      matrixToast("已填入链接下载，点击「解析」或「立即下载」即可保存", "ok");
    }, 80);
  };

  const jumpToMonitorCreator = (pf, profileUrl, label) => {
    if (!profileUrl) return;
    bridge?.selectPlatform?.(pf);
    bridge?.navigate?.("monitors", true);
    setTimeout(() => {
      const createBtn = document.getElementById("wb-create");
      if (createBtn) createBtn.click();
      setTimeout(() => {
        const input = document.getElementById("t-url");
        if (input) {
          input.value = profileUrl;
          input.dispatchEvent(new Event("input", { bubbles: true }));
          input.focus();
        }
        matrixToast(`已带入 ${label || "博主"} 主页链接，核对账号后即可添加监控`, "ok");
      }, 120);
    }, 100);
  };

  const jumpToKeywordCollect = (pf, keyword) => {
    const clean = String(keyword || "").trim().replace(/^#/, "");
    if (!clean) return;
    bridge?.selectPlatform?.(pf);
    bridge?.navigate?.("collections", true);
    setTimeout(() => {
      const createBtn = document.getElementById("wb-create");
      if (createBtn) createBtn.click();
      setTimeout(() => {
        const input = document.getElementById("col-keywords");
        if (input) {
          input.value = clean;
          input.dispatchEvent(new Event("input", { bubbles: true }));
          input.focus();
        }
        matrixToast(`已将「${clean}」带入 ${pf === "instagram" ? "Instagram" : "TikTok"} 关键词采集`, "ok");
      }, 120);
    }, 100);
  };

  const goLoginPlatform = pf => {
    bridge?.selectPlatform?.(pf);
    bridge?.navigate?.("accounts", true);
  };

  const currentLoading = board === "tiktok" ? tkLoading : board === "instagram" ? igLoading : gtLoading;
  const currentData = board === "tiktok" ? tkData : board === "instagram" ? igData : gtData;

  const tkAccounts = useMemo(() => meta.accounts?.tiktok || [], [meta.accounts]);
  const igAccounts = useMemo(() => meta.accounts?.instagram || [], [meta.accounts]);

  return (
    <div className="tr-radar">
      {/* Top Board Selector + Status Strip */}
      <div className="card tr-radar-head-card">
        <div className="tr-board-bar">
          <div className="tr-board-tabs" role="tablist" aria-label="热榜来源切换">
            <button
              type="button"
              role="tab"
              aria-selected={board === "tiktok"}
              className={`tr-board-tab ${board === "tiktok" ? "is-active" : ""}`}
              onClick={() => setBoard("tiktok")}
            >
              <span className="tr-dot tk" />
              <span>TikTok 热门榜</span>
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={board === "instagram"}
              className={`tr-board-tab ${board === "instagram" ? "is-active" : ""}`}
              onClick={() => setBoard("instagram")}
            >
              <span className="tr-dot ig" />
              <span>Instagram 热门话题</span>
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={board === "google"}
              className={`tr-board-tab ${board === "google" ? "is-active" : ""}`}
              onClick={() => setBoard("google")}
            >
              <span className="tr-dot gt" />
              <span>Google 全球热搜</span>
            </button>
          </div>

          <div className="tr-board-meta">
            {currentData?.account_used && (
              <span className="tr-meta-pill">通道：{currentData.account_used}</span>
            )}
            {currentData?.fetched_at && (
              <span className="tr-meta-pill">
                更新于 {fmtTime(currentData.fetched_at)}{currentData.from_cache ? " · 缓存" : " · 实时"}
              </span>
            )}
            <button
              type="button"
              className="sm"
              disabled={currentLoading}
              onClick={() => {
                if (board === "tiktok") loadTikTok(true);
                else if (board === "instagram") loadInstagram(true);
                else loadGoogle(true);
              }}
            >
              <Icon name="refresh" />
              <span>{currentLoading ? "拉取中…" : "刷新实时榜"}</span>
            </button>
          </div>
        </div>

        {/* TikTok Controls */}
        {board === "tiktok" && (
          <div className="tr-filter-stack">
            <div className="tr-cat-strip" role="group" aria-label="TikTok 垂类分区">
              {(meta.tiktok_categories || []).map(cat => (
                <button
                  key={cat.id}
                  type="button"
                  className={`tr-cat-chip ${tkCat === cat.id ? "is-active" : ""}`}
                  onClick={() => setTkCat(cat.id)}
                  title={cat.en}
                >
                  {cat.label}
                </button>
              ))}
            </div>
            <div className="tr-controls-row">
              <label className="tr-ctrl">
                <span>国家 / 地区</span>
                <select value={tkRegion} onChange={e => setTkRegion(e.target.value)}>
                  {(meta.regions || []).map(r => (
                    <option key={r.code} value={r.code}>{r.label}</option>
                  ))}
                </select>
              </label>
              <label className="tr-ctrl">
                <span>排序方式</span>
                <select value={tkSort} onChange={e => setTkSort(e.target.value)}>
                  <option value="play">按播放量最高</option>
                  <option value="like">按点赞数最高</option>
                  <option value="engagement">按互动率最高</option>
                  <option value="comment">按评论数最多</option>
                  <option value="share">按转发数最多</option>
                </select>
              </label>
              {tkAccounts.length > 0 && (
                <label className="tr-ctrl">
                  <span>拉取账号</span>
                  <select value={tkAccountId} onChange={e => setTkAccountId(e.target.value)}>
                    <option value="">自动选择在线账号</option>
                    {tkAccounts.map(a => (
                      <option key={a.id} value={String(a.id)}>{a.nickname}</option>
                    ))}
                  </select>
                </label>
              )}
            </div>
          </div>
        )}

        {/* Instagram Controls */}
        {board === "instagram" && (
          <div className="tr-filter-stack">
            <div className="tr-cat-strip" role="group" aria-label="Instagram 热门预设话题">
              {(meta.instagram_presets || []).map(preset => (
                <button
                  key={preset.tag}
                  type="button"
                  className={`tr-cat-chip ${igTag.toLowerCase() === preset.tag.toLowerCase() ? "is-active" : ""}`}
                  onClick={() => {
                    setIgTag(preset.tag);
                    setIgInput(preset.tag);
                  }}
                >
                  #{preset.tag} · {preset.label}
                </button>
              ))}
            </div>
            <form
              className="tr-controls-row"
              onSubmit={e => {
                e.preventDefault();
                const cleaned = igInput.trim().replace(/^#/, "") || "reels";
                setIgTag(cleaned);
                loadInstagram(true, cleaned);
              }}
            >
              <label className="tr-ctrl tr-ctrl-grow">
                <span>自定义话题标签 (#Hashtag)</span>
                <div className="tr-search-inline">
                  <input
                    value={igInput}
                    onChange={e => setIgInput(e.target.value)}
                    placeholder="输入话题词，如 skincare / ootd / ugc"
                  />
                  <button type="submit" className="ghost sm" disabled={igLoading}>查询话题榜</button>
                </div>
              </label>
              <label className="tr-ctrl">
                <span>榜单类型</span>
                <select value={igTab} onChange={e => setIgTab(e.target.value)}>
                  <option value="top">热门 Top</option>
                  <option value="recent">最新 Recent</option>
                </select>
              </label>
              <label className="tr-ctrl">
                <span>排序</span>
                <select value={igSort} onChange={e => setIgSort(e.target.value)}>
                  <option value="like">按点赞最高</option>
                  <option value="comment">按评论最多</option>
                </select>
              </label>
              {igAccounts.length > 0 && (
                <label className="tr-ctrl">
                  <span>拉取账号</span>
                  <select value={igAccountId} onChange={e => setIgAccountId(e.target.value)}>
                    <option value="">自动选择在线账号</option>
                    {igAccounts.map(a => (
                      <option key={a.id} value={String(a.id)}>{a.nickname}</option>
                    ))}
                  </select>
                </label>
              )}
            </form>
          </div>
        )}

        {/* Google Trends Controls */}
        {board === "google" && (
          <div className="tr-filter-stack">
            <div className="tr-cat-strip" role="group" aria-label="海外国家/地区">
              {(meta.regions || []).map(r => (
                <button
                  key={r.code}
                  type="button"
                  className={`tr-cat-chip ${gtGeo === r.code ? "is-active" : ""}`}
                  onClick={() => setGtGeo(r.code)}
                >
                  {r.label}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Hot Hashtags & BGM Insights (TikTok / Instagram) */}
      {(board === "tiktok" || board === "instagram") && currentData?.ok && (
        <div className="tr-insights-grid">
          {currentData.hot_hashtags?.length > 0 && (
            <div className="card tr-insight-card">
              <div className="tr-insight-head">
                <b>当前榜内高频热词（点击直接发起关键词采集）</b>
                <span className="mut">{currentData.hot_hashtags.length} 个标签</span>
              </div>
              <div className="tr-tag-cloud">
                {currentData.hot_hashtags.map(t => (
                  <button
                    key={t.tag}
                    type="button"
                    className="tr-tag-pill"
                    onClick={() => jumpToKeywordCollect(board, t.tag)}
                    title={`出现 ${t.count} 次 · 累计热度 ${fmtCount(t.total_plays)} · 点击发起采集`}
                  >
                    <span>#{t.tag}</span>
                    <em>{fmtCount(t.total_plays)}</em>
                  </button>
                ))}
              </div>
            </div>
          )}
          {board === "tiktok" && currentData.hot_music?.length > 0 && (
            <div className="card tr-insight-card">
              <div className="tr-insight-head">
                <b>榜内热门 BGM</b>
                <span className="mut">Top {currentData.hot_music.length}</span>
              </div>
              <div className="tr-music-list">
                {currentData.hot_music.slice(0, 6).map((m, idx) => (
                  <div key={`${m.title}-${idx}`} className="tr-music-row">
                    <span className="tr-music-rank">{idx + 1}</span>
                    <div className="tr-music-info">
                      <b title={m.title}>{m.title}</b>
                      <span className="mut">{m.author || "TikTok Audio"} · {fmtCount(m.total_plays)} 播放</span>
                    </div>
                    {m.is_commerce && <span className="tr-badge-comm">可商用</span>}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Loading Skeleton */}
      {currentLoading && !currentData?.items?.length && (
        <div className="card tr-empty-state">
          <div className="tr-spinner" aria-hidden="true" />
          <b>正在拉取实时海外热榜数据…</b>
          <span className="mut">数据直连平台接口并缓存 3 分钟，通常 1–3 秒返回。</span>
        </div>
      )}

      {/* Error / Needs Login State */}
      {!currentLoading && currentData && !currentData.ok && (
        <div className="card tr-empty-state">
          <Icon name="alert" />
          <b>{currentData.needs_account ? "需要先登录对应海外平台账号" : "热榜拉取未返回数据"}</b>
          <span className="mut">{currentData.message || "请检查网络代理或稍后重试。"}</span>
          <div className="tr-empty-actions">
            {currentData.needs_account && (board === "tiktok" || board === "instagram") && (
              <button type="button" onClick={() => goLoginPlatform(board)}>
                前往登录 {board === "instagram" ? "Instagram" : "TikTok"} 账号
              </button>
            )}
            <button
              type="button"
              className="ghost"
              onClick={() => {
                if (board === "tiktok") loadTikTok(true);
                else if (board === "instagram") loadInstagram(true);
                else loadGoogle(true);
              }}
            >
              重新拉取
            </button>
          </div>
        </div>
      )}

      {/* TikTok & Instagram Video/Post Cards */}
      {(board === "tiktok" || board === "instagram") && currentData?.ok && (
        <div className="tr-video-grid">
          {(currentData.items || []).map(item => (
            <article key={item.id} className="card tr-video-card">
              <div className="tr-cover-wrap">
                {item.cover_url ? (
                  <img
                    src={thumbUrl(item.cover_url)}
                    alt={item.desc || item.author?.nickname || "封面"}
                    loading="lazy"
                    onError={e => { e.currentTarget.style.display = "none"; }}
                  />
                ) : null}
                <span className={`tr-rank-badge ${item.rank <= 3 ? "is-top" : ""}`}>#{item.rank}</span>
                {item.duration > 0 && <span className="tr-dur-badge">{fmtDuration(item.duration)}</span>}
                {item.stats?.engagement_rate > 0 && (
                  <span className="tr-eng-badge">互动率 {item.stats.engagement_rate}%</span>
                )}
              </div>

              <div className="tr-card-body">
                <div className="tr-metrics-row">
                  {item.stats?.play_count > 0 && (
                    <span title="播放量">
                      <Icon name="play" />
                      <b>{fmtCount(item.stats.play_count)}</b>
                    </span>
                  )}
                  <span title="点赞数">
                    <Icon name="heart" />
                    <b>{fmtCount(item.stats?.like_count || 0)}</b>
                  </span>
                  <span title="评论数">
                    <Icon name="msg" />
                    <b>{fmtCount(item.stats?.comment_count || 0)}</b>
                  </span>
                  {item.stats?.share_count > 0 && (
                    <span title="转发数">
                      <Icon name="send" />
                      <b>{fmtCount(item.stats.share_count)}</b>
                    </span>
                  )}
                </div>

                <p className="tr-desc" title={item.desc}>{item.desc || "（无正文文案）"}</p>

                {item.hashtags?.length > 0 && (
                  <div className="tr-card-tags">
                    {item.hashtags.slice(0, 4).map(tag => (
                      <button
                        key={tag}
                        type="button"
                        className="tr-mini-tag"
                        onClick={() => jumpToKeywordCollect(board, tag)}
                        title="点击以此标签发起关键词采集"
                      >
                        #{tag}
                      </button>
                    ))}
                  </div>
                )}

                <div className="tr-author-row">
                  {item.author?.avatar ? (
                    <img
                      className="tr-avatar"
                      src={thumbUrl(item.author.avatar)}
                      alt={item.author.nickname}
                      loading="lazy"
                      onError={e => { e.currentTarget.style.display = "none"; }}
                    />
                  ) : (
                    <span className="tr-avatar tr-avatar-ph">{(item.author?.nickname || "?").slice(0, 1).toUpperCase()}</span>
                  )}
                  <div className="tr-author-meta">
                    <b title={item.author?.nickname}>@{item.author?.unique_id || item.author?.nickname}</b>
                    {item.author?.follower_count > 0 && (
                      <span className="mut">{fmtCount(item.author.follower_count)} 粉丝</span>
                    )}
                  </div>
                </div>

                <div className="tr-card-actions">
                  <a className="ghost sm tr-btn-link" href={item.video_url} target="_blank" rel="noopener noreferrer">
                    <Icon name="external" /><span>原链接</span>
                  </a>
                  <button
                    type="button"
                    className="ghost sm"
                    onClick={() => jumpToShareDownload(item.video_url)}
                  >
                    <Icon name="download" /><span>下载</span>
                  </button>
                  {item.author?.profile_url && (
                    <button
                      type="button"
                      className="ghost sm"
                      onClick={() => jumpToMonitorCreator(board, item.author.profile_url, `@${item.author.unique_id || item.author.nickname}`)}
                    >
                      <Icon name="target" /><span>盯博主</span>
                    </button>
                  )}
                </div>
              </div>
            </article>
          ))}
        </div>
      )}

      {/* Google Global Trending Searches */}
      {board === "google" && gtData?.ok && (
        <div className="tr-google-list">
          {(gtData.items || []).map(item => (
            <article key={`${item.rank}-${item.title}`} className="card tr-google-card">
              <div className="tr-google-left">
                <span className={`tr-rank-num ${item.rank <= 3 ? "is-top" : ""}`}>{String(item.rank).padStart(2, "0")}</span>
                <div className="tr-google-main">
                  <div className="tr-google-title-row">
                    <h3>{item.title}</h3>
                    {item.approx_traffic && <span className="tr-traffic-pill">搜索量 {item.approx_traffic}</span>}
                  </div>
                  {item.news?.length > 0 && (
                    <ul className="tr-news-list">
                      {item.news.map((n, i) => (
                        <li key={i}>
                          <a href={n.url} target="_blank" rel="noopener noreferrer">{n.title}</a>
                          {n.source && <span className="mut"> · {n.source}</span>}
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
              <div className="tr-google-actions">
                <button type="button" className="ghost sm" onClick={() => jumpToKeywordCollect("tiktok", item.title)}>
                  <Icon name="hash" /><span>采 TikTok</span>
                </button>
                <button type="button" className="ghost sm" onClick={() => jumpToKeywordCollect("instagram", item.title)}>
                  <Icon name="hash" /><span>采 Instagram</span>
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
