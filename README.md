# 图书管理系统（Django + DRF）

一个用于演示的图书管理 API，包含图书、作者、分类、读者和借阅记录，支持借书、还书、库存校验、借阅上限、搜索、筛选和分页。

## 功能

- 图书 / 作者 / 分类 / 读者 / 借阅记录的 RESTful 增删改查
- 借书：校验库存、读者状态、借阅上限、重复借阅
- 还书：自动归还库存，防止重复归还
- 逾期识别：`status=overdue`、`is_overdue`、`days_overdue`
- 图书搜索与筛选：标题、ISBN、作者、分类、是否有库存
- 统一分页、排序、搜索
- Django Admin 后台管理
- 一键生成演示数据的 `seed_data` 管理命令
- 15 个 API 与种子数据自动化测试

## 快速开始

```bash
uv sync
uv run python manage.py migrate
uv run python manage.py seed_data
uv run python manage.py runserver
```

打开：

- API 根路径：http://127.0.0.1:8000/api/
- Django Admin：http://127.0.0.1:8000/admin/

## 演示账号

| 角色 | 用户名 | 密码 | 说明 |
|---|---|---|---|
| 管理员 | `admin` | `admin123` | 可登录 Admin 和 API |
| 读者 | `alice` | `demo12345` | 关联读者 M2024001 |
| 读者 | `bob` / `carol` / `david` / `emma` | `demo12345` | 其余演示读者 |

> 以上账号仅用于本地演示，正式环境请修改密码并收紧权限。

## API 一览

所有接口以 `/api/` 开头，使用 Basic Auth 或 Session Auth 认证。读取接口允许匿名访问，写入接口需要登录。

| 资源 | 方法与路径 | 说明 |
|---|---|---|
| 分类 | `GET/POST /api/categories/` | 列表 / 新建 |
| 分类 | `GET/PUT/PATCH/DELETE /api/categories/{id}/` | 详情 / 更新 / 删除 |
| 作者 | `GET/POST /api/authors/` | 列表 / 新建 |
| 作者 | `GET/PUT/PATCH/DELETE /api/authors/{id}/` | 详情 / 更新 / 删除 |
| 图书 | `GET/POST /api/books/` | 列表 / 新建 |
| 图书 | `GET/PUT/PATCH/DELETE /api/books/{id}/` | 详情 / 更新 / 删除 |
| 读者 | `GET/POST /api/members/` | 列表 / 新建（同时创建 User） |
| 读者 | `GET/PUT/PATCH/DELETE /api/members/{id}/` | 详情 / 更新 / 删除 |
| 借阅 | `GET/POST /api/loans/` | 列表 / 借书 |
| 借阅 | `GET /api/loans/{id}/` | 借阅详情 |
| 借阅 | `POST /api/loans/{id}/return/` | 还书 |

### 查询参数

通用：

- `?search=关键字`：搜索
- `?ordering=字段`：排序，前缀 `-` 表示倒序
- `?page=2&page_size=20`：分页，`page_size` 最大 100

图书：

- `?category={id}`：按分类筛选
- `?author={id}`：按作者筛选
- `?available=true|false`：是否有库存

借阅记录：

- `?member={id}`：按读者筛选
- `?book={id}`：按图书筛选
- `?status=borrowed|returned|overdue`：按状态筛选

## 调用示例

```bash
# 图书列表（匿名可读）
curl http://127.0.0.1:8000/api/books/?search=三体

# 新建图书（需要登录）
curl -u admin:admin123 \
  -H "Content-Type: application/json" \
  -d '{"isbn":"9780201616224","title":"The Pragmatic Programmer","authors":[4],"category":2,"total_copies":2}' \
  http://127.0.0.1:8000/api/books/

# 借书（due_at 可省略，默认 30 天）
curl -u admin:admin123 \
  -H "Content-Type: application/json" \
  -d '{"book":1,"member":1}' \
  http://127.0.0.1:8000/api/loans/

# 还书
curl -u admin:admin123 -X POST \
  http://127.0.0.1:8000/api/loans/1/return/

# 查询逾期记录
curl "http://127.0.0.1:8000/api/loans/?status=overdue"
```

## 数据模型

| 模型 | 关键字段 | 说明 |
|---|---|---|
| `Category` | `name` | 图书分类 |
| `Author` | `name`、`nationality`、`birth_date` | 作者，与图书多对多 |
| `Book` | `isbn`、`title`、`authors`、`category`、`total_copies`、`available_copies` | 图书与库存 |
| `Member` | `user`、`member_no`、`max_borrow_limit`、`is_active` | 读者，一对一关联 Django User |
| `Loan` | `book`、`member`、`borrowed_at`、`due_at`、`returned_at` | 借阅记录 |

## 重置演示数据

```bash
uv run python manage.py seed_data --reset
```

`--reset` 会删除现有图书、作者、分类、读者及借阅记录后重新生成（不会删除 `admin` 账号）。

## 测试

```bash
uv run python manage.py test library
```

## 项目结构

```
DjangoProject/
├── config/                  # 项目配置包
│   ├── settings.py          # 应用、DRF、数据库配置
│   └── urls.py              # /admin/、/api/、/api-auth/
├── library/                 # 图书管理应用
│   ├── models.py            # Category、Author、Book、Member、Loan
│   ├── services.py          # 借书 / 还书业务逻辑
│   ├── serializers.py       # DRF 序列化器与校验
│   ├── views.py             # ViewSet 与自定义还书接口
│   ├── urls.py              # DRF Router
│   ├── admin.py             # Admin 注册
│   ├── pagination.py        # 分页配置
│   ├── tests.py             # API 测试
│   ├── migrations/
│   └── management/commands/seed_data.py
├── templates/
├── manage.py
└── pyproject.toml
```

## 权限说明

当前配置为 `IsAuthenticatedOrReadOnly`：匿名用户只能读取，登录用户可以写入。这是一个演示项目的简化策略；生产环境建议按角色拆分权限（管理员维护图书和读者，读者只能操作自己的借阅记录）。
