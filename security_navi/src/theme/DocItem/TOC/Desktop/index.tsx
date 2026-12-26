import React, { useEffect, useState } from 'react';
import Desktop from '@theme-original/DocItem/TOC/Desktop';

const STORAGE_KEY = 'toc-collapsed';

/** 右の目次に開閉ボタンを付ける。状態はブラウザに保存し、ページを移っても保つ */
export default function DesktopWrapper(props: Record<string, unknown>): React.ReactElement {
  const [collapsed, setCollapsed] = useState(false);

  // localStorage はビルド時に使えないので、表示後に読み込む
  useEffect(() => {
    try {
      setCollapsed(localStorage.getItem(STORAGE_KEY) === 'true');
    } catch {
      // 保存が禁止されているブラウザでは、毎回開いた状態で始める
    }
  }, []);

  const toggle = () => {
    const next = !collapsed;
    setCollapsed(next);
    try {
      localStorage.setItem(STORAGE_KEY, String(next));
    } catch {
      // 保存できなくても、開閉はできるようにする
    }
  };

  const label = collapsed ? '目次を開く' : '目次を閉じる';
  return (
    <div className={collapsed ? 'toc-panel toc-panel--collapsed' : 'toc-panel'}>
      <button
        type="button"
        className="toc-panel__toggle"
        onClick={toggle}
        aria-expanded={!collapsed}
        aria-label={label}
        title={label}
      >
        {collapsed ? '«' : '目次 »'}
      </button>
      {!collapsed && <Desktop {...props} />}
    </div>
  );
}
