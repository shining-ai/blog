import type {ReactNode} from 'react';
import Link from '@docusaurus/Link';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import Layout from '@theme/Layout';

import styles from './index.module.css';

// ─── データ定義 ───────────────────────────────────────────────

type Section = {
  title: string;
  path: string;
  description: string;
  categories: string[];
};

const SECTIONS: Section[] = [
  {
    title: '基礎',
    path: '/docs/basics/intro',
    description: '機械学習を学ぶ前に押さえておきたい、全体像・数学・Python ライブラリを解説します。',
    categories: ['イントロダクション', '数学', 'Pythonライブラリ'],
  },
  {
    title: '機械学習の手法',
    path: '/docs/ml-methods/intro',
    description: 'データからどう学習するかという枠組みごとに、代表的な手法を解説します。',
    categories: ['教師あり学習', '教師なし学習', '強化学習'],
  },
  {
    title: '深層学習',
    path: '/docs/deep-learning/intro',
    description: 'ニューラルネットワークの基礎から、モデルの部品・モデルアーキテクチャ・学習戦略・生成モデルまでを解説します。',
    categories: ['ニューラルネットワークの基礎', 'モデルの部品', 'モデルアーキテクチャ', '学習戦略', '生成モデル'],
  },
  {
    title: '応用分野',
    path: '/docs/applications/intro',
    description: '画像・言語・時系列・推薦の各分野で、機械学習をどう使うかを解説します。',
    categories: ['画像解析', '自然言語処理', '大規模言語モデル', '時系列分析', '推薦システム'],
  },
  {
    title: 'モデル開発・運用',
    path: '/docs/development/intro',
    description: 'データ準備からモデルの評価、本番運用まで、モデルを作って使い続けるための工程を解説します。',
    categories: ['データ準備', 'モデル選択・評価', '運用・自動化（MLOps）'],
  },
];

type SisterSite = {
  title: string;
  subtitle: string;
  description: string;
  url: string;
};

const SISTER_SITES: SisterSite[] = [
  {
    title: 'アルゴリズム',
    subtitle: 'Algorithm Navi',
    description: 'アルゴリズムとデータ構造を体系的に学べるサイト',
    url: 'https://algorithm.nisshingeppo.com',
  },
];

// ─── コンポーネント ───────────────────────────────────────────

function SectionCard({title, path, description, categories}: Section) {
  return (
    <Link to={path} className={styles.sectionCard}>
      <p className={styles.sectionTitle}>{title}</p>
      <p className={styles.sectionDesc}>{description}</p>
      <div className={styles.tagList}>
        {categories.map(cat => (
          <span key={cat} className={styles.tag}>{cat}</span>
        ))}
      </div>
      <span className={styles.sectionCta}>詳細を見る →</span>
    </Link>
  );
}

// ─── ページ ───────────────────────────────────────────────────

export default function Home(): ReactNode {
  const {siteConfig} = useDocusaurusContext();

  return (
    <Layout
      title={siteConfig.title}
      description="数学基礎から深層学習・MLOpsまで機械学習をコード例と図解で学ぶ">
      <main>

        {/* ── ページヘッダー ── */}
        <div className={styles.pageHeader}>
          <div className="container">
            <p className={styles.siteTitle}>{siteConfig.title}</p>
            <p className={styles.siteSubtitle}>{siteConfig.tagline}</p>
            <p className={styles.siteSubtitle}>記事は順次公開しています。</p>
          </div>
        </div>

        {/* ── セクションカード ── */}
        <section className={styles.sectionsArea}>
          <div className="container">
            <div className={styles.sectionGrid}>
              {SECTIONS.map(s => (
                <SectionCard key={s.title} {...s} />
              ))}
            </div>
          </div>
        </section>

        {/* ── 姉妹サイト ── */}
        <section className={styles.sisterArea}>
          <div className="container">
            <p className={styles.sisterHeading}>関連サイト</p>
            <div className={styles.sisterGrid}>
              {SISTER_SITES.map(s => (
                <a key={s.title} href={s.url} className={styles.sisterCard}>
                  <span className={styles.sisterTitle}>{s.title}</span>
                  <span className={styles.sisterSubtitle}>{s.subtitle}</span>
                  <span className={styles.sisterDesc}>{s.description}</span>
                </a>
              ))}
            </div>
          </div>
        </section>

      </main>
    </Layout>
  );
}
