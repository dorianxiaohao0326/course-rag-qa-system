import { LibraryBig, MessagesSquare, Search, SlidersHorizontal } from '@lucide/vue'

/** 主导航：id 同时是视图标识，App 按 id 切换 views。 */
export const PAGES = [
  { id: 'chat', label: '课程问答', icon: MessagesSquare },
  { id: 'library', label: '知识库', icon: LibraryBig },
  { id: 'search', label: '检索调试', icon: Search },
  { id: 'settings', label: '模型设置', icon: SlidersHorizontal },
]

export const SUGGESTED_QUESTIONS = [
  '什么是回归测试？',
  '黑盒测试和白盒测试有什么区别？',
  '瀑布模型和敏捷开发有什么区别？',
]
