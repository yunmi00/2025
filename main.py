import streamlit as st
import pandas as pd
from dataclasses import dataclass
from typing import Dict, List, Tuple

st.set_page_config(page_title="초등·성인 아침밥 추천기", page_icon="🍽️", layout="wide")

# ------------------------------
# Utilities
# ------------------------------
@dataclass
class Nutrients:
    kcal: float
    protein: float  # g
    fat: float      # g
    carbs: float    # g
    fiber: float    # g
    calcium: float  # mg
    iron: float     # mg

    def __add__(self, other: "Nutrients") -> "Nutrients":
        return Nutrients(
            self.kcal + other.kcal,
            self.protein + other.protein,
            self.fat + other.fat,
            self.carbs + other.carbs,
            self.fiber + other.fiber,
            self.calcium + other.calcium,
            self.iron + other.iron,
        )

    def scale(self, factor: float) -> "Nutrients":
        return Nutrients(
            self.kcal * factor,
            self.protein * factor,
            self.fat * factor,
            self.carbs * factor,
            self.fiber * factor,
            self.calcium * factor,
            self.iron * factor,
        )


def fmt(n: float, unit: str = "") -> str:
    if unit == "kcal":
        return f"{n:.0f} {unit}"
    if unit in ("g", "mg"):
        return f"{n:.1f} {unit}"
    return f"{n:.1f}{unit}"


# ------------------------------
# Ingredient database (per 100 g)
# Values are approximate, compiled from common nutrition tables.
# ------------------------------
ing_db: Dict[str, Tuple[Nutrients, List[str]]] = {
    # staples & dairy
    "현미밥": (Nutrients(153, 3.2, 1.2, 32.0, 2.8, 10, 0.6), []),
    "백미밥": (Nutrients(130, 2.4, 0.3, 28.0, 0.4, 10, 0.2), []),
    "우유": (Nutrients(64, 3.3, 3.6, 4.8, 0.0, 113, 0.0), ["milk"]),
    "그릭요거트": (Nutrients(97, 10.0, 5.0, 3.9, 0.0, 110, 0.0), ["milk"]),
    "치즈": (Nutrients(402, 25.0, 33.0, 1.3, 0.0, 721, 0.7), ["milk"]),
    # protein
    "계란": (Nutrients(143, 12.6, 9.5, 0.7, 0.0, 56, 1.8), ["egg"]),
    "두부": (Nutrients(76, 8.0, 4.8, 1.9, 0.3, 350, 5.4), ["soy"]),
    "닭가슴살(구운)": (Nutrients(165, 31.0, 3.6, 0.0, 0.0, 15, 1.0), []),
    "훈제연어": (Nutrients(117, 18.3, 4.3, 0.0, 0.0, 11, 0.5), ["fish"]),
    "참치캔(물기제거)": (Nutrients(132, 29.0, 1.0, 0.0, 0.0, 10, 1.0), ["fish"]),
    # grains & breads
    "식빵": (Nutrients(265, 9.0, 3.2, 49.0, 2.7, 100, 3.6), ["gluten"]),
    "오트밀": (Nutrients(379, 13.0, 7.0, 67.0, 10.0, 54, 4.7), ["gluten"]),
    "그라놀라": (Nutrients(420, 10.0, 12.0, 68.0, 6.0, 50, 3.0), ["nuts", "gluten"]),
    # spreads & oils & condiments
    "땅콩버터": (Nutrients(588, 25.0, 50.0, 20.0, 6.0, 40, 1.9), ["nuts"]),
    "올리브유": (Nutrients(884, 0.0, 100.0, 0.0, 0.0, 1, 0.0), []),
    "참기름": (Nutrients(884, 0.0, 100.0, 0.0, 0.0, 1, 0.0), []),
    "간장": (Nutrients(53, 8.1, 0.6, 4.9, 0.8, 33, 1.5), ["soy", "gluten"]),
    "마요네즈": (Nutrients(680, 1.0, 75.0, 1.0, 0.0, 15, 0.2), ["egg"]),
    "꿀": (Nutrients(304, 0.3, 0.0, 82.0, 0.2, 6, 0.4), []),
    # fruits & veg
    "바나나": (Nutrients(89, 1.1, 0.3, 23.0, 2.6, 5, 0.3), []),
    "블루베리": (Nutrients(57, 0.7, 0.3, 14.5, 2.4, 6, 0.3), []),
    "딸기": (Nutrients(33, 0.7, 0.3, 8.0, 2.0, 16, 0.4), []),
    "사과": (Nutrients(52, 0.3, 0.2, 14.0, 2.4, 6, 0.1), []),
    "아보카도": (Nutrients(160, 2.0, 15.0, 9.0, 7.0, 12, 0.6), []),
    "방울토마토": (Nutrients(18, 0.9, 0.2, 3.9, 1.2, 10, 0.3), []),
    "양상추": (Nutrients(15, 1.4, 0.2, 2.9, 1.3, 36, 0.5), []),
    "시금치": (Nutrients(23, 2.9, 0.4, 3.6, 2.2, 99, 2.7), []),
    "당근": (Nutrients(41, 0.9, 0.2, 10.0, 2.8, 33, 0.3), []),
    "양파": (Nutrients(40, 1.1, 0.1, 9.3, 1.7, 23, 0.2), []),
    "사과": (Nutrients(52, 0.3, 0.2, 14.0, 2.4, 6, 0.1), []),
    "고구마": (Nutrients(86, 1.6, 0.1, 20.0, 3.0, 30, 0.6), []),
    "김": (Nutrients(35, 5.0, 0.3, 5.1, 0.3, 70, 1.8), []),
    "김치": (Nutrients(15, 1.1, 0.5, 2.4, 1.6, 33, 2.5), []),
    # nuts & seeds
    "아몬드": (Nutrients(579, 21.0, 50.0, 22.0, 12.0, 269, 3.7), ["nuts"]),
}

# ------------------------------
# Recipe definitions
# Each recipe: title, ingredients list (name, grams), steps, tags (for filters), default servings
# ------------------------------
Recipe = Dict[str, object]

recipes: List[Recipe] = [
    {
        "id": "veggie_egg_fried_rice",
        "title": "🥕🍳 야채계란볶음밥 + 우유",
        "ingredients": [
            ("현미밥", 180), ("계란", 100), ("당근", 40), ("양파", 40), ("시금치", 40), ("올리브유", 8), ("간장", 8), ("우유", 200)
        ],
        "steps": [
            "팬에 올리브유를 두르고 다진 당근·양파를 2분간 볶음",
            "풀어 둔 계란을 넣어 스크램블 후 밥과 시금치 투입",
            "간장으로 간하고 2분 더 볶아 완성, 우유 곁들임",
        ],
        "tags": [],
        "time": "10~12분",
    },
    {
        "id": "pb_banana_toast",
        "title": "🍞🥜🍌 땅콩버터 바나나 토스트 + 우유",
        "ingredients": [("식빵", 60), ("땅콩버터", 20), ("바나나", 80), ("우유", 200)],
        "steps": [
            "식빵을 굽고 땅콩버터를 펴 바름",
            "바나나를 슬라이스해 올려 제공",
        ],
        "tags": ["nuts", "gluten", "milk"],
        "time": "5~7분",
    },
    {
        "id": "yogurt_parfait",
        "title": "🍓🥄 요거트 파르페(그릭요거트+그라놀라+베리)",
        "ingredients": [("그릭요거트", 150), ("그라놀라", 40), ("블루베리", 70), ("딸기", 70), ("꿀", 10)],
        "steps": [
            "컵에 요거트 → 베리 → 그라놀라 순으로 층 쌓기",
            "꿀을 약간 둘러 제공",
        ],
        "tags": ["milk", "nuts", "gluten"],
        "time": "3~5분",
    },
    {
        "id": "tofu_scramble_toast",
        "title": "🌱🍞 두부 스크램블 + 토스트",
        "ingredients": [("두부", 150), ("양파", 40), ("시금치", 40), ("올리브유", 6), ("식빵", 60)],
        "steps": [
            "두부를 으깨서 양파·시금치와 함께 4~5분 볶기",
            "올리브유 약간, 간은 소금/후추(선택)",
            "토스트와 곁들여 제공",
        ],
        "tags": ["soy", "gluten"],
        "time": "8~10분",
    },
    {
        "id": "apple_cinnamon_oatmeal",
        "title": "🍎🥣 사과 시나몬 오트밀",
        "ingredients": [("오트밀", 50), ("사과", 120), ("우유", 200), ("꿀", 8)],
        "steps": [
            "우유를 끓이다가 오트밀 투입, 3분 저어가며 끓이기",
            "사과깍두기와 꿀을 넣어 1분 더 끓인 뒤 제공",
        ],
        "tags": ["milk", "gluten"],
        "time": "7~9분",
    },
    {
        "id": "mini_kimbap_tuna",
        "title": "🍙🐟 참치 미니김밥",
        "ingredients": [("백미밥", 180), ("참치캔(물기제거)", 80), ("마요네즈", 12), ("김", 6)],
        "steps": [
            "참치와 마요네즈를 버무림",
            "김 위에 밥을 얇게 펴고 참치를 올려 돌돌 말아 한입 크기로 자르기",
        ],
        "tags": ["fish", "egg"],
        "time": "8~10분",
    },
    # ---------------- Adult-friendly additions ----------------
    {
        "id": "avocado_egg_toast",
        "title": "🥑🍳 아보카도 에그 토스트 + 방울토마토",
        "ingredients": [("식빵", 60), ("아보카도", 80), ("계란", 100), ("방울토마토", 80)],
        "steps": [
            "식빵을 굽고 아보카도를 포크로 으깨서 올림",
            "스크램블 또는 반숙후라이를 올리고 방울토마토 곁들임",
        ],
        "tags": ["gluten", "egg"],
        "time": "7~9분",
    },
    {
        "id": "chicken_salad_brownrice",
        "title": "🥗🍚 닭가슴살 샐러드볼 + 현미밥",
        "ingredients": [("닭가슴살(구운)", 150), ("양상추", 80), ("당근", 40), ("방울토마토", 80), ("올리브유", 8), ("현미밥", 150)],
        "steps": [
            "닭가슴살을 한입 크기로 썰고 채소와 버무리며 올리브유 소량 드레싱",
            "현미밥과 함께 한 그릇으로 제공",
        ],
        "tags": [],
        "time": "10~12분",
    },
    {
        "id": "salmon_rice_bowl",
        "title": "🍣🥑 훈제연어 라이스볼",
        "ingredients": [("현미밥", 180), ("훈제연어", 100), ("아보카도", 60), ("김", 4), ("간장", 6)],
        "steps": [
            "따뜻한 밥 위에 연어와 아보카도 슬라이스를 올림",
            "간장을 살짝 두르고 김가루를 뿌려 마무리",
        ],
        "tags": ["fish", "soy", "gluten"],
        "time": "5~7분",
    },
    {
        "id": "veggie_omelette_sweetpotato",
        "title": "🍳🥔 야채 오믈렛 + 고구마",
        "ingredients": [("계란", 120), ("양파", 40), ("시금치", 50), ("올리브유", 6), ("고구마", 150)],
        "steps": [
            "팬에 올리브유를 두르고 양파를 볶아 단맛을 내기",
            "계란물에 시금치를 섞어 부어 반달 모양으로 접어 익히기",
            "구운/삶은 고구마와 함께 제공",
        ],
        "tags": ["egg"],
        "time": "12~14분",
    },
    {
        "id": "overnight_oats",
        "title": "🌙🥣 오버나이트 오트 + 아몬드",
        "ingredients": [("오트밀", 50), ("우유", 200), ("아몬드", 15), ("사과", 100), ("꿀", 6)],
        "steps": [
            "전날 밤 밀폐용기에 오트밀과 우유를 섞어 냉장",
            "아침에 사과 다이스와 아몬드, 꿀을 얹어 완성",
        ],
        "tags": ["milk", "gluten", "nuts"],
        "time": "전날 2분 + 아침 2분",
    },
    {
        "id": "light_kimchi_tuna_fried_rice",
        "title": "🔥🍚 김치참치볶음밥(라이트)",
        "ingredients": [("백미밥", 180), ("참치캔(물기제거)", 80), ("김치", 80), ("올리브유", 6), ("김", 4)],
        "steps": [
            "팬에 김치와 올리브유를 2~3분 볶아 산미를 날림",
            "밥과 참치를 넣고 2분 더 볶은 뒤 김가루로 마무리",
        ],
        "tags": ["fish"],
        "time": "8~10분",
    },
]

# ------------------------------
# Helper functions
# ------------------------------

def ingredient_nutrition(name: str, grams: float) -> Nutrients:
    per100, _tags = ing_db[name]
    return per100.scale(grams / 100.0)


def recipe_totals(ing_list: List[Tuple[str, float]]) -> Nutrients:
    total = Nutrients(0, 0, 0, 0, 0, 0, 0)
    for n, g in ing_list:
        total += ingredient_nutrition(n, g)
    return total


def recipe_allergens(ing_list: List[Tuple[str, float]]) -> List[str]:
    al: List[str] = []
    for n, _g in ing_list:
        _nut, tags = ing_db[n]
        for t in tags:
            if t not in al:
                al.append(t)
    return al


# ------------------------------
# Sidebar: person info & filters
# ------------------------------
st.sidebar.header("섭취자 정보")
mode = st.sidebar.radio("대상", ["어린이", "성인", "가족 전체"], index=2)
if mode == "어린이":
    age = st.sidebar.select_slider("나이(만)", options=list(range(6, 13)), value=9)
    activity = st.sidebar.selectbox("활동 수준", ["낮음", "보통", "높음"], index=1)
else:
    age = None
    activity = None

st.sidebar.markdown("---")
st.sidebar.subheader("제한/선호")
exclude = st.sidebar.multiselect(
    "제외할 알레르겐/성분", ["milk", "egg", "nuts", "gluten", "fish", "soy"], []
)
veg_pref = st.sidebar.checkbox("채식 위주로 보고 싶어요 (계란·유제품 제외)", value=False)

st.sidebar.markdown("---")
show_shopping = st.sidebar.checkbox("장보기 목록 보기", value=False)

# Energy targets
if mode == "어린이":
    base_table = {6: 1450, 7: 1550, 8: 1650, 9: 1750, 10: 1900, 11: 2050, 12: 2200}
    base = base_table.get(age, 1800)
    mult = {"낮음": 0.95, "보통": 1.0, "높음": 1.1}[activity]
    tee = int(base * mult)
    bf_target = int(tee * 0.25)
    target_label = f"일일 {tee} kcal의 25%"
else:
    # 성인: 간단 기준 (여성 2000, 남성 2400 평균치의 25%) → 500~600 kcal 권장
    bf_target = 550
    target_label = "성인 일반 권장 25% 기준"

st.sidebar.markdown(
    f"**권장 아침 에너지 목표**: 약 **{bf_target} kcal** *({target_label})*"
)

# ------------------------------
# Main
# ------------------------------
st.title("🍽️ 초등·성인 아침밥 추천기")
st.caption("간단 조리법, 영양 성분, 칼로리 계산 & 분량 조절까지!")

# Filter recipes
filtered: List[Recipe] = []
for r in recipes:
    ings: List[Tuple[str, float]] = r["ingredients"]  # type: ignore
    tags = recipe_allergens(ings)
    if veg_pref and ("egg" in tags or "milk" in tags or "fish" in tags):
        continue
    if any(t in tags for t in exclude):
        continue
    filtered.append(r)

if not filtered:
    st.warning("조건에 맞는 메뉴가 없습니다. 제한을 완화해 주세요.")
else:
    # Menu cards
    cols = st.columns(2)
    for i, r in enumerate(filtered):
        with cols[i % 2]:
            st.subheader(r["title"])  # type: ignore
            st.write("⏱ ", r["time"])  # type: ignore
            ings = r["ingredients"]  # type: ignore
            total = recipe_totals(ings)
            gap = total.kcal - bf_target
            badge = "✅ 목표와 비슷" if abs(gap) <= 80 else ("⬆️ 조금 높은 편" if gap > 80 else "⬇️ 조금 낮은 편")

            with st.expander("영양 요약"):
                left, right = st.columns(2)
                with left:
                    st.metric("칼로리", fmt(total.kcal, "kcal"), help="총 에너지")
                    st.write(
                        f"단백질: **{fmt(total.protein, 'g')}**, 지방: **{fmt(total.fat, 'g')}**, 탄수화물: **{fmt(total.carbs, 'g')}**"
                    )
                    st.write(
                        f"식이섬유: {fmt(total.fiber, 'g')} · 칼슘: {fmt(total.calcium, 'mg')} · 철: {fmt(total.iron, 'mg')}"
                    )
                    st.info(badge)
                with right:
                    df = pd.DataFrame(
                        {
                            "재료": [n for n, _ in ings],
                            "중량(g)": [g for _, g in ings],
                            "kcal": [ingredient_nutrition(n, g).kcal for n, g in ings],
                            "단백질(g)": [ingredient_nutrition(n, g).protein for n, g in ings],
                        }
                    )
                    st.dataframe(df, use_container_width=True)

            with st.expander("재료 & 조리법"):
                st.markdown("**필요 재료**")
                st.write(
                    ", ".join([f"{n} {int(g)}g" for n, g in ings])
                )
                st.markdown("**만드는 법**")
                for step in r["steps"]:  # type: ignore
                    st.write("- ", step)

            # Portion adjuster
            with st.expander("분량 조절 / 칼로리 맞추기"):
                factor = st.slider("분량 배수", 0.5, 1.5, 1.0, 0.1, key=r["id"])  # type: ignore
                adj_ings = [(n, g * factor) for n, g in ings]
                adj_total = recipe_totals(adj_ings)
                st.write(
                    f"조절 후 칼로리: **{fmt(adj_total.kcal, 'kcal')}** (단백질 {fmt(adj_total.protein, 'g')}, 지방 {fmt(adj_total.fat, 'g')}, 탄수화물 {fmt(adj_total.carbs, 'g')})"
                )
                if abs(adj_total.kcal - bf_target) <= 80:
                    st.success("아침 목표에 잘 맞는 분량이에요!")
                elif adj_total.kcal < bf_target:
                    st.info("조금 부족해요. 우유 100ml/과일 1/2개/견과류 한 줌을 추가해 보세요.")
                else:
                    st.info("조금 많아요. 밥/빵을 소량 줄이거나 당류 토핑을 줄여 보세요.")

    if show_shopping:
        st.markdown("---")
        st.subheader("🛒 이번 주 장보기 목록(요약)")
        # Aggregate ingredients for visible recipes (default portions)
        bag: Dict[str, float] = {}
        for r in filtered:
            for n, g in r["ingredients"]:  # type: ignore
                bag[n] = bag.get(n, 0) + g
        shop_df = (
            pd.DataFrame({"재료": list(bag.keys()), "필요량(g)": list(bag.values())})
            .sort_values("재료")
            .reset_index(drop=True)
        )
        st.dataframe(shop_df, use_container_width=True)

st.markdown(
    """
> ℹ️ **주의**: 본 앱의 영양값은 일반 표준치 기반의 대략치로, 실제 제품 라벨과 차이가 있을 수 있습니다. 
> 알레르기가 있는 경우 반드시 성분표를 확인해 주세요.
    """
)
