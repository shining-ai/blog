import { themes as prismThemes } from 'prism-react-renderer';
import type { Config } from '@docusaurus/types';
import type * as Preset from '@docusaurus/preset-classic';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import remarkBreaks from './src/remark/breaks';

// This runs in Node.js - Don't use client-side code here (browser APIs, JSX...)

const config: Config = {
  title: '機械学習ナビ',
  tagline: '数学基礎から深層学習・MLOpsまで機械学習を体系的に学べるサイト',
  favicon: 'img/ml_navi_logo.png',

  url: 'https://ml.nisshingeppo.com',
  baseUrl: '/',

  onBrokenLinks: 'throw',
  onBrokenMarkdownLinks: 'warn',

  i18n: {
    defaultLocale: 'en',
    locales: ['en'],
  },

  stylesheets: [
    {
      href: 'https://cdn.jsdelivr.net/npm/katex@0.16.47/dist/katex.min.css',
      type: 'text/css',
      integrity: 'sha384-nH0MfJ44wi1dd7w6jinlyBgljjS8EJAh2JBoRad8a3VDw2K69vfaaqm4WnR+gXtA',
      crossorigin: 'anonymous',
    },
  ],

  plugins: ['docusaurus-plugin-image-zoom'],

  presets: [
    [
      'classic',
      {
        docs: {
          sidebarPath: './sidebars.ts',
          // 未公開（draft: true）の記事に印を付ける。draft は本番に含まれないため、開発サーバーでのみ見える
          sidebarItemsGenerator: async ({ defaultSidebarItemsGenerator, ...args }) => {
            const drafts = new Map(
              args.docs.filter(doc => doc.frontMatter.draft === true).map(doc => [doc.id, doc.title]),
            );
            const items = await defaultSidebarItemsGenerator(args);
            return items.map(item =>
              item.type === 'doc' && drafts.has(item.id)
                ? { ...item, label: `【未公開】${drafts.get(item.id)}` }
                : item,
            );
          },
          remarkPlugins: [remarkMath, remarkBreaks],
          rehypePlugins: [rehypeKatex],
        },
        theme: {
          customCss: './src/css/custom.css',
        },
      } satisfies Preset.Options,
    ],
  ],

  themeConfig: {
    image: 'img/ml_navi_logo.png',
    navbar: {
      title: 'Home',
      logo: {
        alt: 'ML Navi Logo',
        src: 'img/ml_navi_logo.png',
      },
      items: [
        { type: 'docSidebar', sidebarId: 'basicsSidebar', label: '基礎', position: 'left' },
        { type: 'docSidebar', sidebarId: 'mlMethodsSidebar', label: '機械学習の手法', position: 'left' },
        { type: 'docSidebar', sidebarId: 'deepLearningSidebar', label: '深層学習', position: 'left' },
        { type: 'docSidebar', sidebarId: 'applicationsSidebar', label: '応用分野', position: 'left' },
        { type: 'docSidebar', sidebarId: 'developmentSidebar', label: 'モデル開発・運用', position: 'left' },
      ],
    },
    footer: {
      style: 'dark',
      copyright: `Copyright © 2025-${new Date().getFullYear()} 機械学習ナビ All Right Reserved.`,
    },
    docs: {
      sidebar: {
        hideable: true,
      },
    },
    prism: {
      theme: prismThemes.github,
      darkTheme: prismThemes.dracula,
    },
    zoom: {
      selector: '.markdown img',
      background: {
        light: 'rgba(0, 0, 0, 0.7)',
        dark: 'rgba(0, 0, 0, 0.85)',
      },
    },
  } satisfies Preset.ThemeConfig,
};

export default config;
