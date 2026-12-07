-- 用户管理
-- tokenVersion：签发 token 时写进去；停用、重置密码、修改密码时加 1，之前签发的 token 全部失效
ALTER TABLE "User" ADD COLUMN "tokenVersion" INTEGER NOT NULL DEFAULT 0;
ALTER TABLE "User" ADD COLUMN "lastLoginAt" DATETIME;
ALTER TABLE "User" ADD COLUMN "passwordChangedAt" DATETIME;
