"""
商品数据模块
数据来源：DummyJSON 开放 API（https://dummyjson.com/products）
说明：免费公开接口，无需 API Key，共 194 条商品数据
降级策略：网络不可用时自动使用模拟数据
"""
import time
import random
import sys
import os
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

API_BASE = "https://dummyjson.com/products"

# 分类映射（英文 -> 中文）
CATEGORY_MAP = {
    "beauty": "美妆",
    "fragrances": "香水",
    "furniture": "家居",
    "groceries": "食品",
    "home-decoration": "家居装饰",
    "kitchen-accessories": "厨具",
    "laptops": "笔记本",
    "mens-shirts": "男装",
    "mens-shoes": "男鞋",
    "mens-watches": "手表",
    "mobile-accessories": "手机配件",
    "motorcycle": "摩托车",
    "skin-care": "护肤",
    "smartphones": "手机",
    "sports-accessories": "运动",
    "sunglasses": "眼镜",
    "tablets": "平板",
    "tops": "上装",
    "vehicle": "汽车",
    "womens-bags": "女包",
    "womens-dresses": "女装",
    "womens-jewellery": "珠宝",
    "womens-shoes": "女鞋",
    "womens-watches": "手表",
}

# 各分类中文商品名池
CN_PRODUCT_NAMES = {
    "美妆": ["MAC子弹头口红", "YSL方管口红", "纪梵希小羊皮口红", "阿玛尼红管唇釉", "迪奥999口红",
             "NARS高潮腮红", "植村秀砍刀眉笔", "benefit旋转遮瑕", "雅诗兰黛粉底液", "兰蔻气垫BB"],
    "香水": ["香奈儿五号女士香水", "迪奥真我女士香水", "Jo Malone蓝风铃", "爱马仕大地男士香水",
             "祖玛珑牡丹与胭红麝香", "蒂普提克无花果香", "纪梵希活力绅士", "宝格丽水晶女士香水"],
    "家居": ["北欧实木茶几", "简约布艺沙发", "乳胶记忆棉床垫", "电动升降书桌", "实木餐桌椅套装",
             "落地书架置物架", "懒人沙发豆袋", "实木衣柜推拉门"],
    "食品": ["三只松鼠坚果大礼包", "良品铺子零食礼盒", "德芙丝滑牛奶巧克力", "奥利奥夹心饼干",
             "百草味每日坚果", "元气森林气泡水", "农夫山泉矿泉水", "统一老坛酸菜牛肉面",
             "康师傅红烧牛肉面", "旺旺雪饼大礼包"],
    "家居装饰": ["INS风玻璃花瓶", "北欧创意摆件", "香薰蜡烛礼盒", "挂画装饰画三联",
                "绿萝水培植物", "干花永生花摆件", "莫兰迪色系窗帘", "珊瑚绒地毯"],
    "厨具": ["双立人不锈钢锅具套装", "苏泊尔电饭煲", "九阳破壁机", "美的空气炸锅",
             "炊大皇不粘锅", "小熊酸奶机", "膳魔师保温杯", "WMF压力锅"],
    "笔记本": ["苹果MacBook Pro 14寸", "联想ThinkPad X1 Carbon", "华为MateBook X Pro",
               "小米笔记本Pro 15", "戴尔XPS 13", "惠普战66", "华硕灵耀X双屏", "荣耀MagicBook 16"],
    "男装": ["优衣库纯棉POLO衫", "太平鸟男士卫衣", "HM男士修身西装", "GXG休闲夹克",
             "江南布衣男士衬衫", "波司登男士羽绒服", "耐克运动卫衣", "阿迪达斯三条杠卫裤"],
    "男鞋": ["耐克Air Max 270", "阿迪达斯Ultraboost", "新百伦990v5", "李宁悟道运动鞋",
             "安踏氢跑鞋", "特步竞速跑鞋", "回力帆布鞋", "红蜻蜓商务皮鞋"],
    "手表": ["卡西欧小方块手表", "天梭力洛克自动机械表", "西铁城光动能手表",
             "精工5号自动机械表", "华为Watch GT4", "苹果Apple Watch S9", "小米手表S3", "OPPO Watch 4 Pro"],
    "手机配件": ["倍思磁吸无线充电器", "绿联多功能USB-C扩展坞", "罗马仕充电宝20000mAh",
                "苹果MagSafe磁吸支架", "小米氮化镓充电器65W", "品胜数据线三合一", "蓝湾钢化膜全屏", "JOYROOM手机支架"],
    "护肤": ["雅诗兰黛小棕瓶精华", "兰蔻小黑瓶精华液", "SK-II神仙水", "资生堂红腰子精华",
             "Helena Rubinstein赫莲娜绿宝瓶", "科颜氏高保湿霜", "悦木之源菌菇水", "后天气丹面霜"],
    "手机": ["苹果iPhone 15 Pro Max", "华为Mate 60 Pro", "小米14 Ultra", "三星Galaxy S24 Ultra",
             "OPPO Find X7 Ultra", "vivo X100 Pro", "荣耀Magic6 Pro", "一加12"],
    "运动": ["耐克篮球", "Wilson网球拍", "迪卡侬瑜伽垫", "李宁羽毛球拍套装",
             "YONEX羽毛球", "Keep哑铃套装", "安踏运动护膝", "乔丹篮球鞋"],
    "眼镜": ["Ray-Ban雷朋飞行员墨镜", "暴龙偏光太阳镜", "陌森防蓝光眼镜",
             "木九十大框墨镜", "Gentle Monster潮流墨镜", "博士眼镜防辐射", "GUCCI方框墨镜", "Prada三角标墨镜"],
    "平板": ["苹果iPad Pro 12.9寸", "华为MatePad Pro 13.2", "小米平板6 Pro",
             "三星Galaxy Tab S9+", "荣耀平板V8 Pro", "OPPO Pad 2", "联想小新Pad Pro", "华硕灵珑Air平板"],
    "上装": ["优衣库AIRism内搭", "ZARA格纹衬衫", "HM基础款T恤", "波司登轻薄羽绒服",
             "太平鸟格子毛衣", "GXG休闲针织衫", "UR纯色卫衣", "七匹狼保暖内衣"],
    "汽车": ["博世雨刮器套装", "3M汽车贴膜", "米其林轮胎225/55R17",
             "飞利浦LED大灯泡", "固特异四季胎", "嘉实多机油全合成", "杜邦车漆养护蜡", "3M内饰清洗剂"],
    "女包": ["蔻驰COACH托特包", "Michael Kors单肩包", "Kate Spade斜挎包",
             "Furla波浪纹手提包", "Charles&Keith链条包", "小CK贝壳包", "ZARA格纹托特包", "Coach钱包套装"],
    "女装": ["ZARA花卉连衣裙", "HM针织毛衣裙", "优衣库法式衬衫裙", "UR蕾丝吊带裙",
             "太平鸟格纹半裙", "Maje羊毛大衣", "MO&Co阔腿裤套装", "IRO巴黎小黑裙"],
    "珠宝": ["潘多拉串珠手链", "施华洛世奇水晶项链", "六福珠宝黄金手镯",
             "周大福足金吊坠", "蒂芙尼经典系列耳钉", "卡地亚三环戒指", "APM摩纳哥银饰套装", "周生生玫瑰金项链"],
    "女鞋": ["UGG雪地靴", "Jimmy Choo细跟高跟鞋", "Steve Madden厚底鞋",
             "公主日记Mary Jane鞋", "DR.MARTENS马丁靴", "Superga帆布鞋", "CHARLES&KEITH穆勒鞋", "彪马Suede经典板鞋"],
    "摩托车": ["头盔摩托车全盔", "摩托车手套防摔", "摩托车记录仪前后双镜头",
               "机车皮夹克骑行服", "摩托车防水车衣", "后视镜改装广角"],
}


class JDAPIClient:

    def __init__(self):
        self._raw_data = []
        self._fetch_remote()

    def _fetch_remote(self):
        """从 DummyJSON 拉取全部商品数据"""
        try:
            resp = requests.get(
                f"{API_BASE}?limit=100&skip=0",
                timeout=10,
                headers={"User-Agent": "Mozilla/5.0"}
            )
            resp.raise_for_status()
            products = resp.json().get("products", [])
            # 拉第二页（共 194 条）
            resp2 = requests.get(
                f"{API_BASE}?limit=100&skip=100",
                timeout=10,
                headers={"User-Agent": "Mozilla/5.0"}
            )
            resp2.raise_for_status()
            products += resp2.json().get("products", [])
            self._raw_data = products
            print(f"[商品数据] 成功拉取 {len(self._raw_data)} 条商品数据")
        except Exception as e:
            print(f"[商品数据] 拉取失败: {e}，降级为模拟数据")
            self._raw_data = []

    def get_access_token(self):
        return None

    def get_hot_products(self, count: int = 50) -> list:
        """获取热销商品，带热度波动"""
        if not self._raw_data:
            return self._mock_products(count)

        shuffled = self._raw_data.copy()
        random.shuffle(shuffled)

        now = time.strftime("%Y-%m-%d %H:%M:%S")
        # 记录已使用的商品名，避免重复
        used_names: set = set()
        result = []
        for i, item in enumerate(shuffled[:count]):
            category_en = item.get("category", "other")
            category = CATEGORY_MAP.get(category_en, category_en)
            base_hot = int(item.get("rating", 3.0) * item.get("stock", 100) * 1000)
            hot_value = int(base_hot * random.uniform(0.8, 1.2))
            sales_volume = int(item.get("stock", 100) * random.uniform(0.5, 3.0))

            # 从中文商品名池中取名，优先按分类匹配
            cn_pool = CN_PRODUCT_NAMES.get(category, [])
            available = [n for n in cn_pool if n not in used_names]
            if available:
                product_name = random.choice(available)
            else:
                # 池已用完，从所有分类中随机取
                all_names = [n for names in CN_PRODUCT_NAMES.values() for n in names if n not in used_names]
                product_name = random.choice(all_names) if all_names else item.get("title", "未知商品")
            used_names.add(product_name)

            result.append({
                "product_id":   str(item.get("id", i + 1)),
                "product_name": product_name,
                "hot_value":    max(hot_value, 1000),
                "sales_volume": max(sales_volume, 10),
                "price":        round(item.get("price", 0) * 7.2, 2),  # 美元转人民币
                "category":     category,
                "fetch_time":   now,
                "source":       "电商热销商品",
                "rank":         i + 1,
            })

        result.sort(key=lambda x: x["hot_value"], reverse=True)
        print(f"[商品数据] 返回 {len(result)} 条商品（含热度波动）")
        return result

    def _mock_products(self, count: int = 20) -> list:
        """网络不可用时的备用模拟数据"""
        pool = [
            ("iPhone 15 Pro", "手机"), ("华为 Mate 60", "手机"), ("小米 14 Ultra", "手机"),
            ("口红", "美妆"), ("防晒霜", "美妆"), ("精华液", "美妆"),
            ("面膜", "美妆"), ("粉底液", "美妆"),
            ("无线耳机", "数码"), ("充电宝", "数码"), ("智能手表", "数码"),
            ("蓝牙音箱", "数码"), ("机械键盘", "数码"),
            ("连衣裙", "女装"), ("运动鞋", "男鞋"), ("羽绒服", "上装"),
            ("牛仔裤", "男装"), ("T恤", "上装"),
            ("坚果礼盒", "食品"), ("咖啡", "食品"), ("蜂蜜", "食品"),
            ("茶叶", "食品"),
        ]
        selected = random.sample(pool, min(count, len(pool)))
        now = time.strftime("%Y-%m-%d %H:%M:%S")
        return [{
            "product_id":   f"prod_{i+1:04d}",
            "product_name": name,
            "hot_value":    random.randint(50000, 1000000),
            "sales_volume": random.randint(100, 50000),
            "price":        round(random.uniform(9.9, 999.9), 2),
            "category":     cat,
            "fetch_time":   now,
        } for i, (name, cat) in enumerate(selected)]
