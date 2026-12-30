-- MySQL dump 10.13  Distrib 8.0.28, for Win64 (x86_64)
--
-- Host: 127.0.0.1    Database: yixue_ershou
-- ------------------------------------------------------
-- Server version	8.0.28

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Current Database: `yixue_ershou`
--

CREATE DATABASE /*!32312 IF NOT EXISTS*/ `yixue_ershou` /*!40100 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci */ /*!80016 DEFAULT ENCRYPTION='N' */;

USE `yixue_ershou`;

--
-- Table structure for table `categories`
--

DROP TABLE IF EXISTS `categories`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `categories` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL,
  `sort` int NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `categories`
--

LOCK TABLES `categories` WRITE;
/*!40000 ALTER TABLE `categories` DISABLE KEYS */;
INSERT INTO `categories` VALUES (1,'教材书籍',1),(2,'数码电子',2),(3,'生活用品',3),(4,'运动户外',4),(5,'服饰鞋包',5);
/*!40000 ALTER TABLE `categories` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `credit_logs`
--

DROP TABLE IF EXISTS `credit_logs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `credit_logs` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `delta` int NOT NULL,
  `reason` varchar(80) COLLATE utf8mb4_unicode_ci NOT NULL,
  `order_id` int DEFAULT NULL,
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `fk_credit_user` (`user_id`),
  CONSTRAINT `fk_credit_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=7 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `credit_logs`
--

LOCK TABLES `credit_logs` WRITE;
/*!40000 ALTER TABLE `credit_logs` DISABLE KEYS */;
INSERT INTO `credit_logs` VALUES (1,2,4,'完成交易：Python编程：从入门到实践',1,'2026-12-26 03:06:00'),(2,4,2,'完成交易给卖家的信用加分',1,'2026-12-26 03:06:00'),(3,3,2,'完成交易：线性代数教材',7,'2026-12-26 09:04:00'),(4,4,2,'完成交易给卖家的信用加分',7,'2026-12-26 09:04:00'),(5,6,2,'完成二手交易 +2',8,'2026-12-30 17:31:40'),(6,2,2,'完成二手交易 +2',8,'2026-12-30 17:31:40');
/*!40000 ALTER TABLE `credit_logs` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `messages`
--

DROP TABLE IF EXISTS `messages`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `messages` (
  `id` int NOT NULL AUTO_INCREMENT,
  `target_type` varchar(8) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT 'product/want',
  `target_id` int NOT NULL,
  `sender_id` int NOT NULL,
  `content` varchar(300) COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `fk_message_sender` (`sender_id`),
  CONSTRAINT `fk_message_sender` FOREIGN KEY (`sender_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `messages`
--

LOCK TABLES `messages` WRITE;
/*!40000 ALTER TABLE `messages` DISABLE KEYS */;
INSERT INTO `messages` VALUES (1,'product',4,4,'同学你好，电池健康还能发张截图吗？','2026-12-29 06:10:00'),(2,'product',4,2,'可以，截图已发，92% 是设置里查的。','2026-12-29 06:15:00'),(3,'product',2,5,'源码 U 盘是课后习题答案那份吗？','2026-12-29 07:05:00'),(4,'product',9,3,'拍的线是原装还是后来拉的？','2026-12-29 08:08:00'),(5,'want',1,3,'我有一台 iPad 2021 在售，你可以看看 4 号商品。','2026-12-29 07:20:00'),(6,'want',2,2,'我有线性代数+复习全书一套，预算内可以出。','2026-12-29 08:12:00'),(7,'product',4,6,'同学你好，周末可以在图书馆门口面交吗？','2026-12-30 17:31:37'),(8,'want',4,2,'我有一把 87 键红轴，100 元出给你。','2026-12-30 17:31:42');
/*!40000 ALTER TABLE `messages` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `orders`
--

DROP TABLE IF EXISTS `orders`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `orders` (
  `id` int NOT NULL AUTO_INCREMENT,
  `order_no` varchar(24) COLLATE utf8mb4_unicode_ci NOT NULL,
  `product_id` int NOT NULL,
  `buyer_id` int NOT NULL,
  `seller_id` int NOT NULL,
  `price` decimal(8,2) NOT NULL,
  `status` varchar(16) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '待发货' COMMENT '待发货/已交付/已完成/已取消',
  `contact` varchar(60) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '',
  `remark` varchar(120) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '',
  `cancel_reason` varchar(120) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '',
  `created_at` datetime NOT NULL,
  `shipped_at` datetime DEFAULT NULL,
  `completed_at` datetime DEFAULT NULL,
  `cancelled_at` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `order_no` (`order_no`),
  KEY `fk_order_product` (`product_id`),
  KEY `fk_order_buyer` (`buyer_id`),
  KEY `fk_order_seller` (`seller_id`),
  CONSTRAINT `fk_order_buyer` FOREIGN KEY (`buyer_id`) REFERENCES `users` (`id`),
  CONSTRAINT `fk_order_product` FOREIGN KEY (`product_id`) REFERENCES `products` (`id`),
  CONSTRAINT `fk_order_seller` FOREIGN KEY (`seller_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `orders`
--

LOCK TABLES `orders` WRITE;
/*!40000 ALTER TABLE `orders` DISABLE KEYS */;
INSERT INTO `orders` VALUES (1,'YX20261226100001201',2,4,2,18.00,'已完成','小岚 138****0002','图书馆门口面交','','2026-12-26 02:00:00','2026-12-26 03:00:00','2026-12-26 03:05:00',NULL),(2,'YX20261227110502302',5,5,3,59.00,'已交付','漫同学 159****0521','北苑快递柜旁','','2026-12-27 03:00:00','2026-12-27 04:00:00',NULL,NULL),(3,'YX20261228153003303',7,4,3,25.00,'待发货','小岚 138****0002','晚上 7 点后方便','','2026-12-28 07:00:00',NULL,NULL,NULL),(4,'YX20261227190004404',9,5,2,120.00,'已取消','漫同学 159****0521','想砍到 100 被拒','价格没谈拢，抱歉','2026-12-27 11:00:00',NULL,NULL,'2026-12-27 12:00:00'),(5,'YX20261228200005505',11,4,5,95.00,'待发货','小岚 138****0002','','','2026-12-28 12:00:00',NULL,NULL,NULL),(6,'YX20261225093006606',1,5,2,12.00,'已完成','漫同学 159****0521','高数救急，感谢学长','','2026-12-25 01:00:00','2026-12-25 02:00:00','2026-12-25 02:10:00',NULL),(7,'YX20261226161507707',3,4,3,10.00,'已完成','小岚 138****0002','','','2026-12-26 08:00:00','2026-12-26 09:00:00','2026-12-26 09:03:00',NULL),(8,'YX20261230173137057',4,6,2,1650.00,'已完成','13800009999','周末下午都可以，谢谢','','2026-12-30 17:31:37','2026-12-30 17:31:38','2026-12-30 17:31:40',NULL);
/*!40000 ALTER TABLE `orders` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `products`
--

DROP TABLE IF EXISTS `products`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `products` (
  `id` int NOT NULL AUTO_INCREMENT,
  `seller_id` int NOT NULL,
  `category_id` int NOT NULL,
  `title` varchar(80) COLLATE utf8mb4_unicode_ci NOT NULL,
  `subtitle` varchar(120) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '',
  `description` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `price` decimal(8,2) NOT NULL,
  `original_price` decimal(8,2) NOT NULL,
  `quality` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '九成新',
  `image` varchar(120) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'default.svg',
  `status` varchar(16) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '待审核' COMMENT '待审核/在售/已下架/已售出/已驳回',
  `reject_reason` varchar(120) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '',
  `views` int NOT NULL DEFAULT '0',
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `fk_product_seller` (`seller_id`),
  KEY `fk_product_category` (`category_id`),
  CONSTRAINT `fk_product_category` FOREIGN KEY (`category_id`) REFERENCES `categories` (`id`),
  CONSTRAINT `fk_product_seller` FOREIGN KEY (`seller_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=14 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `products`
--

LOCK TABLES `products` WRITE;
/*!40000 ALTER TABLE `products` DISABLE KEYS */;
INSERT INTO `products` VALUES (1,2,1,'高等数学教材（第七版）上册','同济版，笔记齐全','大一带过的教材，重点章节有铅笔笔记，附赠期末复习提纲。仅限校内面交。',12.00,45.00,'八成新','math_book.svg','在售','',156,'2026-12-29 04:00:00'),(2,2,1,'Python编程：从入门到实践','附赠配套源码U盘','刷完前半本，后半本全新。附赠我自己整理的课后习题答案打印版。',18.00,69.00,'九成新','python_book.svg','在售','',203,'2026-12-29 04:10:00'),(3,3,1,'线性代数教材+习题解析','考研党速来','教材和习题解析一起出，无缺页无划线，适合考研二轮复习。',10.00,38.00,'九成新','linear_book.svg','在售','',88,'2026-12-29 04:20:00'),(4,2,2,'iPad 2021 第九代 64G','网课神器，带类纸膜','自用一年，电池健康 92%，屏幕无划痕。含保护壳、类纸膜、充电器。已退出 Apple ID。',1650.00,2499.00,'九成新','ipad.svg','已售出','',515,'2026-12-29 05:00:00'),(5,3,2,'罗技 G102 游戏鼠标','RGB 光效，附原包装','买了半年，换了无线款所以出。按键清脆，滚轮无双击。',59.00,129.00,'九成新','mouse.svg','在售','',167,'2026-12-29 05:15:00'),(6,5,2,'小米手环 7','新入手不合适','抽奖中的，戴了两天不习惯，配件齐全基本全新。',99.00,239.00,'九成新','band.svg','在售','',12,'2026-12-29 07:00:00'),(7,3,3,'宜家宿舍台灯','三档色温，宿舍神器','毕业清仓。灯泡完好，三档触摸调光正常，送全新备用灯泡一个。',25.00,79.00,'八成新','lamp.svg','在售','',96,'2026-12-29 06:00:00'),(8,5,3,'收纳箱三件套','搬宿舍必备','买了只用了一学期，三个尺寸都有，带滑轮那个是中号。',20.00,59.00,'九成新','boxes.svg','在售','',61,'2026-12-29 06:25:00'),(9,2,4,'尤尼克斯羽毛球拍','双拍+球桶一起出','社团退坑。两支拍都拉过线（24 磅），送半桶球和两个手胶。',120.00,329.00,'九成新','racket.svg','在售','',134,'2026-12-29 08:00:00'),(10,3,4,'斯伯丁篮球 764','室内外通用','毕业了没场地打。气嘴完好，皮面磨损轻微。',88.00,199.00,'八成新','basketball.svg','已下架','',77,'2026-12-29 08:20:00'),(11,5,5,'北面双肩书包','通勤书包九成新','女孩子自用，无破损无污渍，内衬干净。尺寸 24L。',95.00,399.00,'九成新','backpack.svg','在售','',145,'2026-12-29 09:00:00'),(12,2,5,'耐克运动跑鞋 42 码','买小了低价出','官网购入穿了一次不合适，鞋盒吊牌都在。',149.00,599.00,'九成新','shoes.svg','待审核','',23,'2026-12-29 09:30:00'),(13,2,2,'罗技 K380 键盘','蓝牙三设备切换','用了半年，电池型，键程舒服。附赠键盘包。',45.00,199.00,'九成新','mouse.svg','已驳回','商品图片与名称不一致，请更换后再提交',0,'2026-12-30 17:31:43');
/*!40000 ALTER TABLE `products` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `users`
--

DROP TABLE IF EXISTS `users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `users` (
  `id` int NOT NULL AUTO_INCREMENT,
  `username` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL,
  `nickname` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL,
  `password_hash` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `role` varchar(16) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'buyer' COMMENT 'buyer/seller/admin',
  `credit_score` int NOT NULL DEFAULT '100',
  `deals` int NOT NULL DEFAULT '0',
  `bio` varchar(120) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '',
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=7 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `users`
--

LOCK TABLES `users` WRITE;
/*!40000 ALTER TABLE `users` DISABLE KEYS */;
INSERT INTO `users` VALUES (1,'admin','平台管理员','pbkdf2:sha256:1000000$b6HOtvU5ucCkjPXq$379ebbd259bc8a0a8ea7670321c10f6510c6e8b9b957e388de8cb229ecd79adb','admin',100,0,'易学二手平台运营与内容审核','2026-12-29 01:00:00'),(2,'xiaochen','陈同学','pbkdf2:sha256:1000000$ULCjYGQH4w8KKvLI$b2a016aa6d35c3a5470820b90c284ab44639c09f70d5c203445d7ad4be481773','seller',110,7,'毕业甩卖，物美价廉，可小刀','2026-12-29 02:00:00'),(3,'xiaobei','北苑学长','pbkdf2:sha256:1000000$uX3FWoePLK3rNFuZ$402bfb45cfa34a3a1614d7d7c0a58e6c980e10d7f6aabaeb129511551033caca','seller',115,9,'北苑 5 栋，线下交易可选图书馆门口','2026-12-29 02:00:00'),(4,'xiaolan','小岚','pbkdf2:sha256:1000000$0JfkZixmXXgM3Ltk$1c80a2d52c746fb1a939d76d47b8c7ad18e26ee3b9fe0d397b0180ad95c2da5f','buyer',104,5,'大二学生，爱好数码与运动','2026-12-29 03:00:00'),(5,'xiaoman','漫同学','pbkdf2:sha256:1000000$b4QFBvWsrmAiLgmi$9e559b87e4c13a13d4c8e383625313dd7bbebad3fcae390458d144e2d6852e02','buyer',98,3,'新生找实惠好物','2026-12-29 03:00:00'),(6,'tester173132','端到端同学','pbkdf2:sha256:1000000$mwKmKzfNXywnSLUD$49af480ba1fc6f3843c4c21246578ca14133d899b04a9d6b20e6bfee9d0d3437','buyer',102,1,'','2026-12-30 17:31:36');
/*!40000 ALTER TABLE `users` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `want_posts`
--

DROP TABLE IF EXISTS `want_posts`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `want_posts` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `category_id` int NOT NULL,
  `title` varchar(60) COLLATE utf8mb4_unicode_ci NOT NULL,
  `budget` decimal(8,2) NOT NULL,
  `description` varchar(300) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '',
  `status` varchar(16) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '征集中' COMMENT '征集中/已成交/已关闭',
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `fk_want_user` (`user_id`),
  KEY `fk_want_category` (`category_id`),
  CONSTRAINT `fk_want_category` FOREIGN KEY (`category_id`) REFERENCES `categories` (`id`),
  CONSTRAINT `fk_want_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `want_posts`
--

LOCK TABLES `want_posts` WRITE;
/*!40000 ALTER TABLE `want_posts` DISABLE KEYS */;
INSERT INTO `want_posts` VALUES (1,5,2,'求购二手平板（网课记笔记用）',1200.00,'预算 1200 以内，iPad 或安卓平板都行，希望电池健康 85% 以上，校内面交。','征集中','2026-12-29 07:00:00'),(2,4,1,'收考研数学复习全书一套',30.00,'张宇或汤家凤都可以，笔记多一点没关系，越全越好。','已成交','2026-12-29 06:00:00'),(3,3,4,'求购二手山地车（毕业骑行）',300.00,'捷安特或美利达，刹车变速正常即可，顺路可去宿舍自提。','征集中','2026-12-29 08:30:00'),(4,6,2,'求购二手机械键盘',150.00,'87 键，轴体顺滑即可，校内面交。','征集中','2026-12-30 17:31:41');
/*!40000 ALTER TABLE `want_posts` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-12-30 17:31:45
