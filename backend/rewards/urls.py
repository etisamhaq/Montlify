from django.urls import path
from . import views

app_name = 'rewards'

urlpatterns = [
    path('balance/', views.RewardBalanceView.as_view(), name='balance'),
    path('transactions/', views.CoinTransactionListView.as_view(), name='transactions'),
    path('tiers/', views.RedemptionTierListView.as_view(), name='tiers'),
    path('redeem/', views.RedeemView.as_view(), name='redeem'),
    path('achievements/', views.AchievementListView.as_view(), name='achievements'),
    path('leaderboard/', views.LeaderboardView.as_view(), name='leaderboard'),
]
