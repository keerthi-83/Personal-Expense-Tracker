import csv

from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Sum, Count, Max, Q
from django.http import HttpResponse
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.views import LoginView
from django.contrib import messages

from .models import Expense
from .forms import ExpenseForm


def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = UserCreationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = UserCreationForm()

    return render(request, 'register.html', {
        'form': form
    })


class CustomLoginView(LoginView):
    template_name = 'login.html'
    authentication_form = AuthenticationForm
    redirect_authenticated_user = True


@login_required
def home(request):
    expenses = Expense.objects.filter(
        user=request.user
    ).order_by('-date')

    search_query = request.GET.get('search', '').strip()
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')
    selected_category = request.GET.get('category', '')

    if search_query:
        expenses = expenses.filter(
            Q(category__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    if start_date:
        expenses = expenses.filter(date__gte=start_date)

    if end_date:
        expenses = expenses.filter(date__lte=end_date)

    if selected_category:
        expenses = expenses.filter(category=selected_category)

    summary = expenses.aggregate(
        total=Sum('amount'),
        count=Count('id'),
        highest=Max('amount')
    )

    category_data = (
        expenses
        .values('category')
        .annotate(total=Sum('amount'))
        .order_by('category')
    )

    monthly_data = (
        expenses
        .values('date__year', 'date__month')
        .annotate(total=Sum('amount'))
        .order_by('date__year', 'date__month')
    )

    categories = (
        Expense.objects
        .filter(user=request.user)
        .values_list('category', flat=True)
        .distinct()
        .order_by('category')
    )

    if request.method == 'POST':
        form = ExpenseForm(request.POST)

        if form.is_valid():
            expense = form.save(commit=False)
            expense.user = request.user
            expense.save()
            return redirect('home')
    else:
        form = ExpenseForm()

    return render(request, 'base.html', {
        'expenses': expenses,
        'form': form,
        'summary': summary,
        'category_data': category_data,
        'monthly_data': monthly_data,
        'categories': categories,
        'search_query': search_query,
        'start_date': start_date,
        'end_date': end_date,
        'selected_category': selected_category,
    })


@login_required
def export_expenses(request):
    expenses = Expense.objects.filter(
        user=request.user
    ).order_by('-date')

    search_query = request.GET.get('search', '').strip()
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')
    selected_category = request.GET.get('category', '')

    if search_query:
        expenses = expenses.filter(
            Q(category__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    if start_date:
        expenses = expenses.filter(date__gte=start_date)

    if end_date:
        expenses = expenses.filter(date__lte=end_date)

    if selected_category:
        expenses = expenses.filter(category=selected_category)

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = (
        'attachment; filename="my_expenses.csv"'
    )

    writer = csv.writer(response)

    writer.writerow([
        'Date',
        'Category',
        'Description',
        'Amount'
    ])

    for expense in expenses:
        writer.writerow([
            expense.date,
            expense.category,
            expense.description,
            expense.amount
        ])

    return response


@login_required
def delete_expense(request, id):
    expense = get_object_or_404(
        Expense,
        id=id,
        user=request.user
    )

    if request.method == 'POST':
        expense.delete()

    return redirect('home')


@login_required
def edit_expense(request, id):
    expense = get_object_or_404(
        Expense,
        id=id,
        user=request.user
    )

    if request.method == 'POST':
        form = ExpenseForm(request.POST, instance=expense)

        if form.is_valid():
            form.save()
            return redirect('home')
    else:
        form = ExpenseForm(instance=expense)

    return render(request, 'edit.html', {
        'form': form,
        'expense': expense
    })