import { LibraryBig, MessagesSquare, Search, SlidersHorizontal } from '@lucide/vue'

/** 主导航：id 同时是视图标识，App 按 id 切换 views。 */
export const PAGES = [
  { id: 'chat', label: '条目', icon: MessagesSquare },
  { id: 'library', label: '藏书', icon: LibraryBig },
  { id: 'search', label: '索引', icon: Search },
  { id: 'settings', label: '编纂设置', icon: SlidersHorizontal },
]

export const SUGGESTED_QUESTIONS = [
  '什么是回归测试？',
  '黑盒测试和白盒测试有什么区别？',
  '瀑布模型和敏捷开发有什么区别？',
]
