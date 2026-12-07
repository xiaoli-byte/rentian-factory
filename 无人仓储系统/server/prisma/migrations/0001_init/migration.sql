-- CreateTable
CREATE TABLE "User" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "username" TEXT NOT NULL,
    "displayName" TEXT NOT NULL,
    "role" TEXT NOT NULL,
    "passwordHash" TEXT NOT NULL,
    "active" BOOLEAN NOT NULL DEFAULT true,
    "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- CreateTable
CREATE TABLE "Sku" (
    "code" TEXT NOT NULL PRIMARY KEY,
    "name" TEXT NOT NULL,
    "spec" TEXT NOT NULL DEFAULT '',
    "unitsPerTote" INTEGER NOT NULL DEFAULT 100,
    "isExample" BOOLEAN NOT NULL DEFAULT true
);

-- CreateTable
CREATE TABLE "Cell" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "kind" TEXT NOT NULL,
    "skuCode" TEXT,
    "active" BOOLEAN NOT NULL DEFAULT true
);

-- CreateTable
CREATE TABLE "Slot" (
    "code" TEXT NOT NULL PRIMARY KEY,
    "rack" INTEGER NOT NULL,
    "side" TEXT NOT NULL,
    "col" INTEGER NOT NULL,
    "level" INTEGER NOT NULL,
    "aisle" INTEGER NOT NULL,
    "x" REAL NOT NULL,
    "y" REAL NOT NULL,
    "h" REAL NOT NULL,
    "status" TEXT NOT NULL DEFAULT 'empty',
    "toteCode" TEXT,
    "locked" BOOLEAN NOT NULL DEFAULT false,
    "lockReason" TEXT
);

-- CreateTable
CREATE TABLE "Tote" (
    "code" TEXT NOT NULL PRIMARY KEY,
    "state" TEXT NOT NULL DEFAULT 'empty',
    "skuCode" TEXT,
    "qty" INTEGER NOT NULL DEFAULT 0,
    "batch" TEXT,
    "machine" TEXT,
    "producedAt" DATETIME,
    "locType" TEXT NOT NULL DEFAULT 'yard',
    "locRef" TEXT,
    "updatedAt" DATETIME NOT NULL
);

-- CreateTable
CREATE TABLE "ToteMove" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "toteCode" TEXT NOT NULL,
    "at" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "from" TEXT NOT NULL,
    "to" TEXT NOT NULL,
    "taskCode" TEXT
);

-- CreateTable
CREATE TABLE "Task" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "code" TEXT NOT NULL,
    "type" TEXT NOT NULL,
    "status" TEXT NOT NULL DEFAULT 'pending',
    "priority" INTEGER NOT NULL DEFAULT 5,
    "toteCode" TEXT,
    "from" TEXT NOT NULL,
    "to" TEXT NOT NULL,
    "robotId" TEXT,
    "orderId" INTEGER,
    "note" TEXT,
    "error" TEXT,
    "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "startedAt" DATETIME,
    "finishedAt" DATETIME
);

-- CreateTable
CREATE TABLE "Robot" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "kind" TEXT NOT NULL,
    "model" TEXT NOT NULL,
    "enabled" BOOLEAN NOT NULL DEFAULT true,
    "odometer" REAL NOT NULL DEFAULT 0,
    "runSeconds" REAL NOT NULL DEFAULT 0,
    "lastFault" TEXT
);

-- CreateTable
CREATE TABLE "Station" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" TEXT NOT NULL,
    "mode" TEXT NOT NULL DEFAULT 'auto',
    "open" BOOLEAN NOT NULL DEFAULT true
);

-- CreateTable
CREATE TABLE "OutboundOrder" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "code" TEXT NOT NULL,
    "customer" TEXT NOT NULL DEFAULT '',
    "status" TEXT NOT NULL DEFAULT 'open',
    "createdBy" TEXT NOT NULL DEFAULT '',
    "simulated" BOOLEAN NOT NULL DEFAULT false,
    "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "finishedAt" DATETIME
);

-- CreateTable
CREATE TABLE "OrderLine" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "orderId" INTEGER NOT NULL,
    "skuCode" TEXT NOT NULL,
    "qty" INTEGER NOT NULL,
    "allocatedQty" INTEGER NOT NULL DEFAULT 0,
    "pickedQty" INTEGER NOT NULL DEFAULT 0,
    CONSTRAINT "OrderLine_orderId_fkey" FOREIGN KEY ("orderId") REFERENCES "OutboundOrder" ("id") ON DELETE RESTRICT ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "Pick" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "lineId" INTEGER NOT NULL,
    "orderId" INTEGER NOT NULL,
    "toteCode" TEXT NOT NULL,
    "qty" INTEGER NOT NULL,
    "pickedQty" INTEGER NOT NULL DEFAULT 0,
    "status" TEXT NOT NULL DEFAULT 'planned',
    "stationId" INTEGER,
    "taskCode" TEXT,
    "doneAt" DATETIME,
    "doneBy" TEXT,
    CONSTRAINT "Pick_lineId_fkey" FOREIGN KEY ("lineId") REFERENCES "OrderLine" ("id") ON DELETE RESTRICT ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "AuditLog" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "at" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "user" TEXT NOT NULL,
    "action" TEXT NOT NULL,
    "target" TEXT NOT NULL DEFAULT '',
    "detail" TEXT NOT NULL DEFAULT ''
);

-- CreateTable
CREATE TABLE "Alarm" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "at" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "level" TEXT NOT NULL,
    "source" TEXT NOT NULL,
    "message" TEXT NOT NULL,
    "key" TEXT,
    "acked" BOOLEAN NOT NULL DEFAULT false,
    "ackedBy" TEXT,
    "ackedAt" DATETIME
);

-- CreateTable
CREATE TABLE "ProductionCount" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "day" TEXT NOT NULL,
    "cell" TEXT NOT NULL,
    "inspected" INTEGER NOT NULL DEFAULT 0,
    "ng" INTEGER NOT NULL DEFAULT 0,
    "totes" INTEGER NOT NULL DEFAULT 0
);

-- CreateTable
CREATE TABLE "Setting" (
    "key" TEXT NOT NULL PRIMARY KEY,
    "value" TEXT NOT NULL
);

-- CreateIndex
CREATE UNIQUE INDEX "User_username_key" ON "User"("username");

-- CreateIndex
CREATE UNIQUE INDEX "Slot_toteCode_key" ON "Slot"("toteCode");

-- CreateIndex
CREATE INDEX "Slot_aisle_status_idx" ON "Slot"("aisle", "status");

-- CreateIndex
CREATE INDEX "Slot_status_idx" ON "Slot"("status");

-- CreateIndex
CREATE INDEX "Tote_skuCode_state_idx" ON "Tote"("skuCode", "state");

-- CreateIndex
CREATE INDEX "Tote_locType_idx" ON "Tote"("locType");

-- CreateIndex
CREATE INDEX "ToteMove_toteCode_idx" ON "ToteMove"("toteCode");

-- CreateIndex
CREATE UNIQUE INDEX "Task_code_key" ON "Task"("code");

-- CreateIndex
CREATE INDEX "Task_status_idx" ON "Task"("status");

-- CreateIndex
CREATE INDEX "Task_createdAt_idx" ON "Task"("createdAt");

-- CreateIndex
CREATE INDEX "Task_finishedAt_idx" ON "Task"("finishedAt");

-- CreateIndex
CREATE INDEX "Task_type_status_idx" ON "Task"("type", "status");

-- CreateIndex
CREATE UNIQUE INDEX "OutboundOrder_code_key" ON "OutboundOrder"("code");

-- CreateIndex
CREATE INDEX "Pick_toteCode_status_idx" ON "Pick"("toteCode", "status");

-- CreateIndex
CREATE INDEX "Pick_orderId_idx" ON "Pick"("orderId");

-- CreateIndex
CREATE INDEX "AuditLog_at_idx" ON "AuditLog"("at");

-- CreateIndex
CREATE INDEX "Alarm_acked_idx" ON "Alarm"("acked");

-- CreateIndex
CREATE INDEX "Alarm_key_idx" ON "Alarm"("key");

-- CreateIndex
CREATE UNIQUE INDEX "ProductionCount_day_cell_key" ON "ProductionCount"("day", "cell");

