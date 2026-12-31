from rest_framework.response import Response
from django.db import transaction
from django.db.models import Q
from rest_framework.decorators import api_view, throttle_classes, renderer_classes
from .serializers import MenuItemSerializer, CategorySerializer
from rest_framework.renderers import JSONRenderer, BrowsableAPIRenderer, TemplateHTMLRenderer
from .models import MenuItem, Category
from rest_framework import status
from django.http import HttpResponse
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404
from django.core.paginator import Paginator, EmptyPage
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.decorators import permission_classes
from rest_framework.throttling import AnonRateThrottle
from .paginators import PaginatorPageLimt as Pagination
from django.contrib.auth.models import Group, User
from .throttle import TenMinutesThrottle , FiftyMinuteThrottle
from django.db.models import Q, F
from .serializers import TableSerializer
from .permission import IsStaff
import json
from django.contrib.auth import authenticate, login
from .models import Table, ReservationTable, FinalBill
from django.http import JsonResponse
from .serializers import ReservationSerializer

# Create your views here.

@api_view(['POST'])
def login_api(request):
    username = request.data.get('username')
    password = request.data.get('password')

    user = authenticate(username=username, password=password)

    if user is not None:
        login(request, user)

        return JsonResponse({'message':'logined success'}, status=200)
    else:
        return JsonResponse({"message":"Invalid Credentials"}, status=400)

    


@api_view(['GET', 'POST'])
@renderer_classes([BrowsableAPIRenderer, JSONRenderer])
def catagoryView(request):
    if request.method == 'GET':
        category = Category.objects.all()
        categorySerializer = CategorySerializer(category, many=True)
        return Response(categorySerializer.data)
    if request.method == 'POST':
        if not request.user.is_authenticated or not request.user.is_staff:
            return Response({"detail":"Admin privileges required."}, status.HTTP_403_FORBIDDEN)
        postCatagorySerializer = CategorySerializer(data=request.data, many=True)
        postCatagorySerializer.is_valid(raise_exception=True)
        postCatagorySerializer.save()
        return Response(postCatagorySerializer.data, status.HTTP_201_CREATED)




@api_view(['GET', 'POST', ])
@renderer_classes([  JSONRenderer, TemplateHTMLRenderer])
def menuItemsViews(request):
    
    if request.method == 'GET':
        discount_sesion = bool(MenuItem.get_is_discount_session)
        if discount_sesion:
            discount = MenuItem.get_discount

        
        free_tables = Table.objects.filter(is_reserved=False).all().order_by('id')
        tableSerializer = TableSerializer(free_tables, many=True)


        items = MenuItem.objects.select_related('category').all().order_by('id')

        catagory_name = request.query_params.get('category')
        price_to = request.query_params.get('price')
        search = request.query_params.get('search')
        ordering = request.query_params.get('ordering')
        perpage = request.query_params.get('perpage', default=10)
        page = request.query_params.get('page', default=1)
        query = request.GET.get("q", "").strip()

        if catagory_name:
            items = items.filter(catagory__title=catagory_name)
        if price_to:
            items = items.filter(price=price_to)
        if search:
            items = items.filter(catagory__title__istartswith=search)
        if ordering:
            if ordering == "reversed__price":
                items = items.order_by("-price")
            elif ordering == "reversed__stock":
                items = items.order_by('-inventory')
            elif ordering == "reversed__title":
                items.order_by('-catagory__title')
            else:
                ordered_list = ordering.split(",")
                items = items.order_by(*ordered_list)

        try:
            items = items.filter(
                Q(price__icontains=int(query))
            )
        except ValueError:
            items = items.filter(
                Q(title__icontains=query)
                | Q(category__slug__icontains=query)
            )

        if catagory_name and price_to:
            items = items.filter(
                Q(category__title__icontains=catagory_name)
                & Q(price=int(price_to))
            )

        


        if int(perpage) > Pagination.page_limit:
            return HttpResponseBadRequest(f"Error {HttpResponseBadRequest.status_code} The limit of per page data is {Pagination.page_limit}" )

        paginator = Paginator(items, per_page=perpage)
        try:
            items = paginator.page(number=page)
        except EmptyPage:
            items = []

        


        itemsSerializer = MenuItemSerializer(items, many=True)
        return Response(
            {
                "items":itemsSerializer.data,
                "free_tables":tableSerializer.data
            },
            template_name='data.html'
        )
    
    if request.method == "POST":
        if not request.user.is_authenticated or not request.user.is_staff:
            return Response({"detail":"Admin privileges required."}, status.HTTP_403_FORBIDDEN)
        itemsSerializer = MenuItemSerializer(data=request.data, many=True)
        itemsSerializer.is_valid(raise_exception=True)
        itemsSerializer.save()
        return Response(itemsSerializer.data, status.HTTP_201_CREATED)




@api_view(['GET', 'POST', 'DELETE'])
@renderer_classes([JSONRenderer, BrowsableAPIRenderer])
def singleMenuViews(request, id):
    item = get_object_or_404(MenuItem, pk=id)
    itemSerializer = MenuItemSerializer(item)
    if request.method == "DELETE":
        if not request.user.is_authenticated or not request.user.is_staff:
            return Response({"detail":"Admin privileges required."}, status.HTTP_403_FORBIDDEN)
        item.delete()
        return HttpResponse('Item deleted sussesfuly')
    return Response(itemSerializer.data)




@api_view(['GET', 'POST'])
@renderer_classes([BrowsableAPIRenderer, JSONRenderer])
@permission_classes([IsAdminUser])
@throttle_classes([FiftyMinuteThrottle])
def hardcodedData(request):
    data = {
        "name":"deba",
        "branch":"CE&IoT"
    }

    return Response(data)




@api_view()
@permission_classes([IsAuthenticated, IsAdminUser])
def secreate(request):
    return Response(
        {
            "name":"deba",
            "age":18
        }
    )



@api_view()
@permission_classes([IsAuthenticated])
def manager_only(request):
    if request.user.groups.filter(name="Manager").exists():
        return Response(
            {
                "message":"This only show to manager"
            }
        )
    else:
        return Response(
            {"mesage":"You are not authorized"}, status.HTTP_403_FORBIDDEN
        )



@api_view()
@throttle_classes([AnonRateThrottle])
def anon_user(request):
    return Response(
        {
            "message":"This is for anon client"
        }
    )


@api_view()
@throttle_classes([TenMinutesThrottle])
@permission_classes([IsAuthenticated])
def user_client(request):
    return Response(
        {
            "message":"This is for Auth User client"
        }
    )



@api_view(['POST'])
@permission_classes([IsAdminUser])
def manage_user(request):
    username = request.data['username']
    managers = Group.objects.get(name='Manager')
    if username:
        if request.method == 'POST':
            user = get_object_or_404(User, username=username)
            managers.user_set.add(user)
            return Response({"message":"ok"})
        if request.method == 'DELETE':
            user = get_object_or_404(User, username=username)
            managers.user_set.remove(user)
            return Response({'message':'done'})

    return Response({'message':'No data provided'})


def get_total_bill( order : dict) -> float:
    total_bill = 0

    try:
        for key in order:
            item_price = MenuItem.objects.get(id=key)
            item_price_after_task = MenuItemSerializer(item_price, many=False).after_task(item_price)
            price_per_item = item_price_after_task * order[key]
            total_bill += price_per_item
    except (TypeError, MenuItem.DoesNotExist):
        return JsonResponse({"error":"Invalid Credentials"}, status=400)

    return total_bill



@api_view(['POST'])
@renderer_classes([JSONRenderer])
@permission_classes([IsAuthenticated])
def reservation_table_api(request):
    order_data = request.data.get('menuList')
    username = request.user.username
    table_no = request.data.get('table-no')
    if order_data is None:
        order_data = request.data.get('menu')
    if not table_no:
        table_no = request.data.get('table_no')

    if isinstance(order_data, str):

        try:
            order_data = json.loads(order_data)
        except json.JSONDecodeError:
            return JsonResponse({"message":"unformat json"}, status=400)

    if not isinstance(order_data, dict) or not isinstance(order_data.get("orders"), list):
        return JsonResponse({"message":"unformat json"}, status=400)

    items = {}

    # TypeError: string indices must be integers, not 'str'
    
    for order in order_data["orders"]:
        if not isinstance(order, dict) or "item_id" not in order or "quantity" not in order:
            return JsonResponse({"error":"Data is modifyed"}, status=400)
        item_id = order["item_id"]
        quantity = order["quantity"]
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0 or quantity > 10:
            return JsonResponse({"error":"Data is modifyed"}, status=400)
        items[item_id] = items.get(item_id, 0) + order["quantity"]


    total_bill = get_total_bill( items)

    if not total_bill or isinstance(total_bill, JsonResponse):
        return JsonResponse({"message":"Data is modifyed"}, status=400)


    try:
        table_number = int(table_no)
    except (TypeError, ValueError):
        return JsonResponse({"message":"Invalid table"}, status=400)

    with transaction.atomic():
        try:
            table = Table.objects.select_for_update().get(table_no=table_number)
        except Table.DoesNotExist:
            return JsonResponse({"message":"Table not found"}, status=404)
        if table.is_reserved:
            return JsonResponse({"message":"Table is reserved"}, status=400)

        reservation = ReservationTable(
            user=request.user,
            username=username,
            menuItems=order_data,
            table_no=table,
            total_bill=float(total_bill),
        )
        reservation.save()

        table.is_reserved = True
        table.save(update_fields=["is_reserved"])

    return JsonResponse({"message":"table booked"}, status= 201)


@api_view(['GET','POST'])
@permission_classes([IsStaff])
def final_biiling(request):

    if request.method == "GET":

        unbilled_tables = ReservationTable.objects.select_related('table_no').filter(billing=False).all().order_by('-booked_at')
        unbilled_tablesSerializer = ReservationSerializer(unbilled_tables, many=True)

        return Response({"unbilled_tables":unbilled_tablesSerializer.data}, status=200)

    if request.method == "POST":
        reserv_id = request.data.get('reserv_id')
        try:
            reserv_id = int(reserv_id)
            if reserv_id <= 0:
                raise ValueError
        except (TypeError, ValueError):
            return JsonResponse({"message":"Invalid reservation id"}, status=400)

        with transaction.atomic():
            try:
                billing_user = ReservationTable.objects.select_for_update().select_related("table_no").get(id=reserv_id)
            except ReservationTable.DoesNotExist:
                return JsonResponse({"message":"Reservation not found"}, status=404)

            if billing_user.billing:
                return JsonResponse({"message":"Reservation already billed"}, status=409)

            billing = FinalBill(user=billing_user, total_bill=billing_user.total_bill)
            billing.save()
            billing_user.table_no.is_reserved = False
            billing_user.table_no.save(update_fields=["is_reserved"])
            billing_user.billing = True
            billing_user.save(update_fields=["billing"])

        return JsonResponse({"message":"billing done"}, status=201)
