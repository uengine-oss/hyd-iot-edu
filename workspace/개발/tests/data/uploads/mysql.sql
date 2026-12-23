CREATE TABLE `work_orders` (
  `id` int(11) NOT NULL AUTO_INCREMENT COMMENT '번호',
  `qty` decimal(10,2) DEFAULT NULL COMMENT '수량',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='작업 지시';
