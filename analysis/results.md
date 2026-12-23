# Results

Written by `pipeline/check_results.py` from `sql/queries.sql`.

## Where do parcels run late?

| Town | Parcels | Late | Share of parcels | Share of late parcels |
|---|---|---|---|---|
| Polokwane | 18,330 | 27.5% | 4% | 21% |
| Kimberley | 9,148 | 27.5% | 2% | 11% |
| George | 13,718 | 25.0% | 3% | 14% |
| Mthatha | 9,140 | 24.8% | 2% | 10% |
| Mbombela | 18,616 | 2.8% | 4% | 2% |
| Pretoria | 65,815 | 2.8% | 14% | 8% |
| Durban | 60,745 | 2.7% | 13% | 7% |
| Johannesburg | 121,453 | 2.7% | 26% | 14% |
| East London | 18,436 | 2.4% | 4% | 2% |
| Bloemfontein | 23,259 | 2.4% | 5% | 2% |
| Cape Town | 79,550 | 2.2% | 17% | 7% |
| Gqeberha | 28,139 | 1.7% | 6% | 2% |

## Where do the hours go?

| Step | Hours for an average parcel | Share |
|---|---|---|
| Packing | 22.5 | 33% |
| Waiting for a truck | 8.5 | 12% |
| On the road | 12.0 | 17% |
| Waiting for a van | 17.6 | 25% |
| At the door, with repeat visits | 8.4 | 12% |

## Which courier is the best?

| Courier | Parcels | Late, as seen | Rank | Late, on the same routes | Fair rank |
|---|---|---|---|---|---|
| Hadeda | 97,211 | 6.6% | 5 | 3.6% | 1 |
| Weaver | 88,853 | 5.3% | 4 | 4.6% | 2 |
| Hoopoe | 92,647 | 4.6% | 2 | 5.3% | 3 |
| Kingfisher | 94,226 | 4.2% | 1 | 6.1% | 4 |
| Sunbird | 93,412 | 4.6% | 3 | 7.0% | 5 |

## Does a locker help?

| Delivered to | Parcels | First visit missed | Late |
|---|---|---|---|
| Locker | 163,671 | 0.0% | 2.4% |
| Home | 302,678 | 13.2% | 6.5% |

## What if the van went to the four small towns on other days?

| Plan | Trips a week | Late in the test months | Days |
|---|---|---|---|
| Today | 2 | 26.5% | George: Tue + Thu, Kimberley: Tue + Thu, Mthatha: Tue + Thu, Polokwane: Tue + Thu |
| Best 2 days | 2 | 21.2% | George: Mon + Thu, Kimberley: Wed + Fri, Mthatha: Mon + Thu, Polokwane: Mon + Wed |
| Best 3 days | 3 | 6.3% | George: Mon + Wed + Thu, Kimberley: Mon + Wed + Thu, Mthatha: Mon + Wed + Thu, Polokwane: Mon + Wed + Thu |
| Best 4 days | 4 | 3.6% | George: Mon + Wed + Thu + Fri, Kimberley: Mon + Wed + Thu + Fri, Mthatha: Mon + Wed + Thu + Fri, Polokwane: Mon + Wed + Thu + Fri |
| Best 5 days | 5 | 2.0% | George: Mon + Tue + Wed + Thu + Fri, Kimberley: Mon + Tue + Wed + Thu + Fri, Mthatha: Mon + Tue + Wed + Thu + Fri, Polokwane: Mon + Tue + Wed + Thu + Fri |
