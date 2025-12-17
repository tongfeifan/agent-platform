# Agent Platform 前端管理板块设计文档

## 1. 项目概述

### 1.1 设计目标
- 用户主要关注智能体管理，工作空间作为隐式上下文
- **工作空间（Projects）显示在左侧边栏**，通过下拉菜单切换
- 用户信息显示在左侧边栏底部
- 工作空间管理集成在左侧边栏中
- 完整的权限控制系统（OWNER/DEVELOPER/VIEWER）
- 参考 flowith 的布局风格：左侧边栏 + 主内容区

### 1.2 技术栈
- **框架**: React 19 + TypeScript
- **构建工具**: Vite
- **UI 组件库**: Ant Design 6.x
- **数据获取**: React Query (@tanstack/react-query)
- **HTTP 客户端**: Axios
- **API 代码生成**: Orval（从 OpenAPI 规范生成）

## 2. 目录结构

```
src/
├── pages/                          # 页面组件
│   ├── auth/
│   │   ├── LoginPage.tsx          # 登录页面
│   │   └── RegisterPage.tsx       # 注册页面
│   ├── management/
│   │   ├── DashboardPage.tsx      # Dashboard 首页（设计待定）
│   │   ├── AgentDetailPage.tsx    # 智能体详情页（主内容区）
│   │   └── WorkspacesPage.tsx     # 工作空间管理页面
│   └── runtime/                   # 运行板块（后续实现）
│       └── ...
│
├── components/                     # 可复用组件
│   ├── layout/
│   │   ├── MainLayout.tsx         # 主布局组件（左侧边栏 + 主内容区）
│   │   ├── Sidebar.tsx            # 左侧边栏组件（包含 Logo、工作空间、智能体、用户信息）
│   │   └── ProtectedRoute.tsx    # 路由保护组件
│   │
│   ├── workspace/
│   │   ├── WorkspaceSection.tsx   # 工作空间区域（侧边栏中）
│   │   ├── WorkspaceList.tsx      # 工作空间列表
│   │   ├── WorkspaceItem.tsx      # 工作空间列表项
│   │   ├── WorkspaceCreateModal.tsx    # 创建工作空间弹窗
│   │
│   ├── workspace/
│   │   ├── WorkspaceSection.tsx   # 工作空间区域（侧边栏中）
│   │   ├── WorkspaceList.tsx      # 工作空间列表
│   │   ├── WorkspaceItem.tsx      # 工作空间列表项
│   │   ├── WorkspaceCreateModal.tsx    # 创建工作空间弹窗
│   │   ├── WorkspaceEditModal.tsx       # 编辑工作空间弹窗
│   │   ├── WorkspaceDeleteConfirm.tsx  # 删除确认对话框
│   │   ├── WorkspaceMembersTable.tsx   # 成员列表表格
│   │   ├── WorkspaceMemberAddModal.tsx  # 添加成员弹窗
│   │   └── WorkspaceRoleBadge.tsx      # 角色标签
│   │
│   ├── sidebar/
│   │   ├── AgentsSection.tsx      # 智能体区域（侧边栏中）
│   │   ├── AgentsList.tsx         # 智能体列表（侧边栏）
│   │   ├── AgentItem.tsx          # 智能体列表项（侧边栏）
│   │   ├── AgentSearchInput.tsx   # 智能体搜索框（侧边栏）
│   │   └── RecentAgents.tsx       # 最近访问的智能体（侧边栏）
│   │
│   ├── agent/
│   │   ├── AgentCreateModal.tsx   # 创建智能体弹窗
│   │   ├── AgentEditModal.tsx     # 编辑智能体弹窗
│   │   ├── AgentDeleteConfirm.tsx # 删除确认对话框
│   │   ├── AgentDetail.tsx        # 智能体详情组件
│   │   ├── AgentConfigEditor.tsx  # 智能体配置编辑器（预留接口，实现待定）
│   │   ├── AgentConfigForm.tsx    # 配置表单组件
│   │   ├── AgentPublishModal.tsx # 发布智能体弹窗
│   │   ├── AgentUnpublishConfirm.tsx # 取消发布确认对话框
│   │   ├── AgentConfigValidator.tsx # 配置验证组件
│   │   └── AgentPermissionGuard.tsx # 权限守卫组件
│   │
│   ├── auth/
│   │   ├── LoginForm.tsx          # 登录表单
│   │   └── RegisterForm.tsx       # 注册表单
│   │
│   ├── common/
│   │   ├── EmptyState.tsx         # 空状态组件
│   │   ├── ErrorBoundary.tsx      # 错误边界组件
│   │   └── RoleBadge.tsx          # 角色标签（从 permissions 移过来，简化）
│   │
│   └── permissions/
│       ├── PermissionGuard.tsx    # 权限守卫组件
│       └── PermissionDenied.tsx   # 权限不足提示组件
│
├── contexts/                      # React Context
│   ├── AuthContext.tsx            # 认证上下文（用户信息、Token）
│   └── WorkspaceContext.tsx       # 工作空间上下文（当前工作空间）
│
├── hooks/                         # 自定义 Hooks
│   ├── useAuth.ts                 # 认证相关 hooks
│   ├── useWorkspaces.ts           # 工作空间相关 hooks（封装 React Query）
│   ├── useAgents.ts               # 智能体相关 hooks（封装 React Query）
│   └── usePermissions.ts          # 权限相关 hooks
│
├── api/                           # API 客户端（自动生成）
│   ├── mutator.ts                 # Axios 实例配置
│   ├── management/                # 管理服务 API
│   │   ├── users/
│   │   ├── workspaces/
│   │   ├── agents/
│   │   └── types/
│   └── runtime/                  # 运行时服务 API
│
├── routes/                        # 路由配置
│   ├── index.tsx                  # 路由配置
│   └── routes.ts                  # 路由定义
│
├── utils/                         # 工具函数
│   ├── format.ts                  # 格式化工具
│   ├── validation.ts              # 表单验证规则
│   ├── constants.ts               # 常量定义
│   ├── helpers.ts                 # 辅助函数
│   └── storage.ts                 # localStorage 工具（最近访问记录）
│
└── types/                         # TypeScript 类型定义
    └── index.ts
```

## 3. 路由设计

### 3.1 路由结构

```
/                                    # 根路径（重定向到登录或管理首页）
├── /login                          # 登录页面
├── /register                       # 注册页面
└── /management                     # 管理板块（需要登录）
    ├── /                           # Dashboard 首页（默认页面）
    ├── /agents/:id                 # 智能体详情
    └── /workspaces                 # 工作空间管理
        ├── /                       # 工作空间列表
        ├── /:id                    # 工作空间详情
        └── /:id/members            # 工作空间成员管理
```

### 3.2 路由保护

- 所有 `/management/*` 路由需要登录认证
- 未登录用户访问管理页面自动跳转到 `/login`
- Token 过期自动清除并跳转登录页

## 4. 布局设计

### 4.1 整体布局结构

参考 flowith 的布局风格，采用**左侧边栏 + 主内容区**的结构：

```
┌──────────────┬─────────────────────────────────────┐
│              │                                     │
│   左侧边栏    │           主内容区                  │
│              │                                     │
│  - Logo      │  - 当前工作空间标题和统计            │
│  - 导航菜单   │  - 智能体列表/详情                  │
│  - Projects  │  - 操作区域                         │
│  - Agents    │                                     │
│  - 用户信息   │                                     │
│              │                                     │
└──────────────┴─────────────────────────────────────┘
```

### 4.2 左侧边栏（Sidebar）设计

#### 4.2.1 顶部区域
```
┌─────────────────┐
│  Agent Platform │  ← Logo
└─────────────────┘
```

**功能**：
- 显示 Logo
- 后续可根据需要添加导航菜单

#### 4.2.2 Projects（工作空间）区域

**折叠状态**：
```
┌─────────────────┐
│ Projects    [+] │  ← 标题 + 创建按钮
└─────────────────┘
```

**展开状态**：
```
┌─────────────────┐
│ Projects    [+] │
├─────────────────┤
│ 📁 我的工作空间  │  ← 当前工作空间（高亮）
│    5个智能体     │
│                 │
│ 📁 团队工作空间  │  ← 其他工作空间
│    12个智能体    │
│                 │
│ 📁 项目A        │
│    3个智能体     │
│                 │
│ + 创建工作空间   │  ← 创建按钮
│ ⚙️ 管理工作空间  │  ← 管理入口
└─────────────────┘
```

**功能**：
- 显示当前工作空间（高亮显示，带文件夹图标）
- 显示所有有权限的工作空间列表
- 每个工作空间显示：名称、智能体数量
- 点击工作空间切换当前工作空间
- 创建工作空间按钮
- 管理工作空间入口（跳转到管理页面）

#### 4.2.3 Agents（智能体）区域

```
┌─────────────────┐
│ Agents       ▼  │
│ [🔍 搜索...]    │  ← 搜索框（前端过滤）
├─────────────────┤
│ 📋 所有智能体    │
│  - 智能体1       │
│  - 智能体2       │
│  - 智能体3       │
│                 │
│ ⭐ 最近访问      │
│  - 智能体1       │  ← 最近访问（localStorage）
│  - 智能体3       │
└─────────────────┘
```

**功能**：
- **搜索框**：前端实时搜索过滤智能体列表
- **所有智能体**：显示当前工作空间下的所有智能体列表（列表视图）
- **最近访问**：显示最近访问的智能体（存储在 localStorage，最多显示 N 个）
- 点击智能体跳转到详情页
- 访问智能体时自动更新最近访问记录

#### 4.2.4 底部用户信息区域

```
┌─────────────────┐
│                 │
│  [头像] 用户名   │
│      邮箱        │
│                 │
│  个人设置        │
│  退出登录        │
└─────────────────┘
```

**功能**：
- 显示用户头像、用户名、邮箱
- 点击显示下拉菜单：个人设置、退出登录

### 4.3 主内容区（Content Area）

#### 4.3.1 顶部标题栏

**默认状态（Dashboard）**：
```
┌─────────────────────────────────────────────┐
│ 📁 我的工作空间    3个智能体 · 1个已发布    │
│                    [+ 创建智能体]            │
└─────────────────────────────────────────────┘
```

**选择智能体后**：
```
┌─────────────────────────────────────────────┐
│ 🤖 智能体名称     状态：已发布 · v1.0.0     │
│                    [编辑] [发布] [删除]      │
└─────────────────────────────────────────────┘
```

显示：
- 当前工作空间名称和图标（默认状态）
- 或当前智能体名称和状态（选择智能体后）
- 统计信息（智能体数量、已发布数量等）
- 操作按钮（创建、编辑、发布、删除等，根据权限显示）

#### 4.3.2 主要内容

根据状态显示不同内容：
- **默认状态（Dashboard）**：欢迎页面或空状态（提示选择智能体或创建智能体）
- **选择智能体后**：智能体详情页（详情信息、配置编辑等）
- **工作空间管理**：工作空间列表和管理功能（独立页面）

## 5. 核心组件设计

### 5.1 认证模块

#### LoginPage.tsx
- 登录表单（用户名/密码）
- 登录成功后存储 Token，跳转到管理首页
- 记住登录状态（可选）

#### RegisterPage.tsx
- 注册表单（用户名、邮箱、密码等）
- 注册成功后自动登录

### 5.2 智能体管理模块

#### DashboardPage.tsx（默认页面）
**功能**：
- Dashboard 页面设计待定
- 预留接口，后续完善
- 当前可显示欢迎信息或空状态
- 提示用户从左侧边栏选择智能体
- 或显示"创建智能体"按钮（需要 DEVELOPER 权限）

#### AgentDetailPage.tsx（主内容区）
**布局**：
- 顶部：智能体名称、状态、版本等信息
- 操作按钮：编辑、发布、删除等（根据权限显示）
- 主要内容：智能体详情信息

**功能**：
- 显示智能体详细信息
- 编辑基础信息（需要 DEVELOPER 权限）
- 编辑配置（需要 DEVELOPER 权限，配置编辑器组件待定）
- 验证配置（需要 DEVELOPER 权限）
- 发布/取消发布（需要 DEVELOPER 权限）
- 删除智能体（需要 OWNER 权限）
- **访问时自动更新最近访问记录**（存储到 localStorage）

**权限控制**：
- 编辑/发布按钮：需要 DEVELOPER 权限
- 删除按钮：需要 OWNER 权限

**配置编辑器**：
- 预留接口，具体实现待定

### 5.3 工作空间管理模块

#### WorkspacesPage.tsx
**功能**：
- 显示用户有权限的所有工作空间列表
- 创建工作空间
- 编辑工作空间（需要 DEVELOPER 权限）
- 删除工作空间（需要 OWNER 权限）
- 成员管理入口（需要 OWNER 权限）

#### WorkspaceMembersPage.tsx
**功能**：
- 显示工作空间成员列表
- 添加成员（需要 OWNER 权限）
- 修改成员角色（需要 OWNER 权限）
- 移除成员（需要 OWNER 权限）

### 5.4 权限组件

#### PermissionGuard.tsx
```typescript
<PermissionGuard 
  requiredRole="DEVELOPER" 
  workspaceId={workspaceId}
>
  {/* 需要 DEVELOPER 权限才能看到的内容 */}
</PermissionGuard>
```

#### RoleBadge.tsx
显示角色标签，不同角色不同颜色：
- OWNER: 红色/金色
- DEVELOPER: 蓝色
- VIEWER: 灰色

## 6. 状态管理

### 6.1 AuthContext

```typescript
interface AuthContextType {
  user: UserResponse | null;
  token: string | null;
  isAuthenticated: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
  updateUser: (user: UserResponse) => void;
}
```

**功能**：
- 管理用户信息和 Token
- 提供登录/登出方法
- Token 自动添加到 API 请求头

### 6.2 WorkspaceContext

```typescript
interface WorkspaceContextType {
  currentWorkspace: WorkspaceResponse | null;
  workspaces: WorkspaceResponse[];
  switchWorkspace: (workspaceId: number) => void;
  refreshWorkspaces: () => void;
}
```

**功能**：
- 管理当前选中的工作空间
- 管理用户有权限的所有工作空间列表
- 提供切换工作空间方法
- 切换工作空间时自动刷新相关数据

## 7. API 集成

### 7.1 Axios 配置（mutator.ts）

```typescript
// 自动添加 Authorization header
// Token 从 AuthContext 获取
// 401 错误自动处理（清除 Token，跳转登录页）
```

### 7.2 React Query Hooks

使用 Orval 自动生成的 hooks：
- `useGetAgents()` - 获取智能体列表
- `useCreateAgent()` - 创建智能体
- `useUpdateAgent()` - 更新智能体
- `useDeleteAgent()` - 删除智能体
- `usePublishAgent()` - 发布智能体
- 等等...

### 7.3 自定义 Hooks

封装业务逻辑：
- `useWorkspaces()` - 封装工作空间相关的 React Query hooks
- `useAgents()` - 封装智能体相关的 React Query hooks
- `usePermissions()` - 权限检查相关 hooks

## 8. 权限控制

### 8.1 权限级别

- **VIEWER**: 查看权限
  - 查看工作空间
  - 查看智能体
  - 查看智能体配置
  
- **DEVELOPER**: 编辑权限
  - VIEWER 的所有权限
  - 创建/编辑智能体
  - 编辑智能体配置
  - 发布/取消发布智能体
  - 编辑工作空间信息

- **OWNER**: 完全权限
  - DEVELOPER 的所有权限
  - 删除智能体
  - 删除工作空间
  - 管理成员（添加/修改/移除）

### 8.2 权限检查方式

1. **组件级别**：使用 `PermissionGuard` 组件包裹需要权限的内容
2. **按钮级别**：根据权限显示/隐藏操作按钮
3. **API 级别**：后端验证权限，前端处理 403 错误

### 8.3 权限提示

- 无权限时显示提示信息
- 操作按钮根据权限禁用或隐藏
- 权限不足时显示友好的错误提示

## 9. 交互流程

### 9.1 登录流程

```
用户访问 /login
  ↓
输入用户名/密码
  ↓
调用登录 API
  ↓
获取 Token 和用户信息
  ↓
存储 Token 到 localStorage
  ↓
设置 AuthContext
  ↓
获取用户有权限的工作空间列表
  ↓
设置默认工作空间（第一个或上次选择的）
  ↓
跳转到 /management（Dashboard）
  ↓
左侧边栏显示工作空间列表和智能体列表
  ↓
主内容区显示 Dashboard（欢迎页或空状态）
```

### 9.2 工作空间切换流程

```
用户在左侧边栏的 Projects 区域
  ↓
点击某个工作空间
  ↓
更新 WorkspaceContext（当前工作空间）
  ↓
更新左侧边栏高亮状态
  ↓
刷新左侧边栏的 Agents 列表（显示新工作空间的智能体）
  ↓
更新主内容区顶部标题（工作空间名称和统计）
  ↓
如果之前选择了智能体，清空选择，显示默认页面
```

### 9.3 智能体选择流程

```
用户在左侧边栏的 Agents 区域
  ↓
点击某个智能体
  ↓
路由跳转到 /management/agents/:id
  ↓
更新主内容区顶部标题（智能体名称和状态）
  ↓
主内容区显示智能体详情页
  ↓
左侧边栏高亮当前选中的智能体
  ↓
更新最近访问记录（存储到 localStorage）
  ↓
刷新左侧边栏的"最近访问"区域
```

### 9.4 创建智能体流程

```
用户在默认页面或顶部标题栏点击"创建智能体"
  ↓
打开创建弹窗
  ↓
填写智能体信息（自动使用当前工作空间）
  ↓
提交创建请求（需要 DEVELOPER 权限）
  ↓
创建成功，刷新左侧边栏的 Agents 列表
  ↓
自动选择新创建的智能体，跳转到详情页
  ↓
关闭弹窗
```

### 9.4 权限检查流程

```
用户尝试执行操作（如编辑智能体）
  ↓
检查用户在当前工作空间的角色
  ↓
如果角色不足：
  - 操作按钮不显示或禁用
  - API 请求返回 403 错误时显示友好提示
```

## 10. 样式设计

### 10.1 主题配置

使用 Ant Design 的主题定制：
请按照以下设计语言创作UI页面：
1. 视觉风格：极简清新风，以白色/浅灰色为基底，留白充足，整体干净通透
2. 配色逻辑：主色调为黑白灰极简色系，辅助色用低饱和度浅紫、浅蓝等柔和色彩（仅用于功能标签、按钮等关键交互元素）
3. 布局结构：采用“左侧侧边导航栏+右侧主内容区”的分栏布局，左侧导航层级清晰（区分功能入口、项目列表等模块），右侧主内容区按功能模块分区呈现
4. 组件样式：
- 按钮/标签：圆角矩形形态，轻量底色（无厚重阴影）
- 功能模块：以浅灰细边框/轻微淡阴影做区域分隔，呈现卡片式轻量包裹
- 控件元素：开关、下拉等交互控件采用扁平化简约样式
5. 排版规则：
- 标题用稍大字号的无衬线粗体
- 正文用清晰的无衬线常规字体，通过字号、粗细区分信息层级
- 背景添加细微点阵纹理（低调增强质感，不干扰内容）

### 10.2 响应式设计

- 桌面端：完整布局
- 移动端：抽屉自动全屏，表格响应式

## 11. 布局细节设计

### 11.1 左侧边栏样式

**宽度**：
- 默认：240px
- 折叠状态：64px（仅显示图标）

**样式特点**：
- 浅色背景（#fafafa 或白色）
- 当前选中项高亮显示
- 悬停效果
- 图标 + 文字布局

### 11.2 主内容区样式

**布局**：
- 左侧边栏固定，主内容区自适应宽度
- 顶部标题栏固定（可选）
- 内容区域可滚动

**响应式**：
- 移动端：左侧边栏可收起/展开
- 小屏幕：左侧边栏默认收起

### 11.3 工作空间区域交互

**展开/折叠**：
- 默认展开显示工作空间列表
- 可折叠隐藏列表（仅显示标题）
- 点击工作空间项切换当前工作空间

**创建/管理**：
- "+ 创建工作空间"：打开创建弹窗
- "⚙️ 管理工作空间"：跳转到工作空间管理页面

### 11.4 Agents 区域交互

**搜索功能**：
- 搜索框位于 Agents 区域顶部
- 实时过滤显示智能体列表（前端搜索）
- 搜索关键词高亮显示（可选）

**最近访问**：
- 存储在 localStorage，键名：`recent_agents_${workspaceId}`
- 最多保存 N 个最近访问的智能体（建议 5-10 个）
- 按访问时间倒序排列
- 访问智能体时自动更新记录
- 切换工作空间时显示对应工作空间的最近访问记录

## 12. 待讨论事项

### 12.1 功能相关（已决定）

**已确定的功能**：
- ✅ **智能体视图**：仅使用列表视图，不使用卡片视图
- ✅ **搜索功能**：左侧边栏 Agents 区域支持前端搜索（过滤显示）
- ✅ **最近访问**：支持最近访问的智能体（存储在 localStorage，前端管理）
- ✅ **智能体模板**：暂不实现
- ✅ **配置编辑器**：暂不实现，预留接口
- ✅ **收藏功能**：不实现

**待决定的功能**：
- [ ] Dashboard 页面具体设计？（当前先做简单欢迎页）
- [ ] 工作空间搜索功能（侧边栏中）？（暂不实现）

### 12.2 交互相关（简化）
- [ ] 删除操作是否需要二次确认？（建议：需要）
- [ ] 左侧边栏是否需要折叠功能？（暂不实现）

### 12.3 布局相关（简化）
- [ ] 左侧边栏宽度（240px / 280px）？（默认 240px）
- [ ] 移动端侧边栏交互方式（抽屉/覆盖）？（后续实现）

### 12.4 技术相关（简化）
- [ ] Token 存储方式（localStorage / sessionStorage / cookie）？（默认：localStorage）
- [ ] Token 刷新机制？（后续实现）

## 13. 实现优先级

### Phase 1: 基础布局和认证
1. 认证模块（登录/注册）
2. 主布局组件（左侧边栏 + 主内容区）
3. 左侧边栏组件（Logo、工作空间区域、智能体区域、用户信息）
4. Dashboard 页面（简单欢迎页或空状态）

### Phase 2: 工作空间功能
1. 工作空间区域组件（侧边栏中）
2. 工作空间切换功能
3. 工作空间管理页面（基础 CRUD）
4. 成员管理功能（后续实现）

### Phase 3: 智能体管理
1. 左侧边栏 Agents 区域（智能体列表 + 搜索）
2. 智能体详情页（基础信息展示和编辑）
3. 最近访问记录功能（localStorage）
4. 权限控制集成（按钮显示/隐藏）

### Phase 4: 高级功能（后续实现）
1. 智能体配置编辑器（预留接口）
2. 配置验证
3. 发布/取消发布功能
4. 成员管理详细功能

## 13. 参考资料

- [Ant Design 文档](https://ant.design/)
- [React Query 文档](https://tanstack.com/query/latest)
- [Orval 文档](https://orval.dev/)
- 后端 API 文档：`/docs/management-service/index.html`

