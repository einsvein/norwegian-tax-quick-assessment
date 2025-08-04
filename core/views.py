import json
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.translation import gettext as _

def index(request):
    """Landing page with quick assessment link"""
    return render(request, 'core/index.html')

@csrf_exempt
def quick_assessment(request):
    """One-page dynamic assessment tool"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            direction = data.get('direction')
            
            if direction == 'arriving':
                return handle_arriving_assessment(data)
            elif direction == 'leaving':
                return handle_leaving_assessment(data)
            elif direction == 'treaty':
                return handle_treaty_assessment(data)
            else:
                return JsonResponse({'error': _('Invalid direction')}, status=400)
                
        except json.JSONDecodeError:
            return JsonResponse({'error': _('Invalid JSON')}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return render(request, 'core/quick_assessment.html')

def handle_arriving_assessment(data):
    """Handle arriving Norway assessment with exact same logic as arriving app"""
    
    # Extract form data
    income_year = data.get('income_year')
    departure_country = data.get('departure_country')
    arrival_date = data.get('arrival_date')
    departure_date_from_origin = data.get('departure_date_from_origin')
    
    # Basic validation
    if not all([income_year, departure_country, arrival_date]):
        return JsonResponse({
            'status': 'incomplete',
            'next_question': 'basic_info',
            'message': 'Please provide income year, departure country, and arrival date'
        })
    
    # Parse dates for calculations
    try:
        from datetime import datetime
        arrival_dt = datetime.strptime(arrival_date, '%Y-%m-%d')
        if departure_date_from_origin:
            departure_dt = datetime.strptime(departure_date_from_origin, '%Y-%m-%d')
        else:
            departure_dt = None
    except:
        return JsonResponse({'error': 'Invalid date format'}, status=400)
    
    # EXACT SAME LOGIC AS ARRIVING APP - Day counting rules
    days_in_norway_12_months = data.get('days_in_norway_12_months')
    days_in_norway_36_months = data.get('days_in_norway_36_months')
    
    if days_in_norway_12_months is None:
        # Need to ask about 12-month period
        return JsonResponse({
            'status': 'needs_info',
            'next_question': 'days_12_months',
            'question_text': f'How many days will you stay in Norway in the 12-month period starting from {arrival_date}?',
            'question_type': 'number',
            'field_name': 'days_in_norway_12_months'
        })
    
    # Check 183-day rule
    if int(days_in_norway_12_months) >= 183:
        # Norwegian resident - check if also resident in departure country
        resident_departure_country = data.get('resident_departure_country')
        if resident_departure_country is None:
            return JsonResponse({
                'status': 'needs_info',
                'next_question': 'departure_residency',
                'question_text': f'Will you remain a tax resident in {departure_country} while in Norway?',
                'question_type': 'boolean',
                'field_name': 'resident_departure_country'
            })
        
        if resident_departure_country:
            # Double residency - recommend treaty
            return JsonResponse({
                'status': 'complete',
                'outcome': 'double_tax_treaty',
                'title': '⚖️ Double Tax Residency Detected',
                'details': f'You will be a Norwegian tax resident (183+ days) AND remain resident in {departure_country}.',
                'recommendation': 'treaty_assessment',
                'treaty_countries': ['Norway', departure_country]
            })
        else:
            # Single Norwegian residency
            return JsonResponse({
                'status': 'complete',
                'outcome': 'norwegian_residency_only',
                'title': '🇳🇴 Norwegian Tax Resident Only',
                'details': f'You will become a Norwegian tax resident ({days_in_norway_12_months} days ≥ 183) and will not remain resident in {departure_country}.'
            })
    
    # Check 36-month rule if 12-month rule not met
    if days_in_norway_36_months is None:
        return JsonResponse({
            'status': 'needs_info',
            'next_question': 'days_36_months',
            'question_text': f'How many days will you stay in Norway in the 36-month period starting from {arrival_date}?',
            'question_type': 'number',
            'field_name': 'days_in_norway_36_months'
        })
    
    if int(days_in_norway_36_months) >= 270:
        # Same logic as 183-day rule
        resident_departure_country = data.get('resident_departure_country')
        if resident_departure_country is None:
            return JsonResponse({
                'status': 'needs_info',
                'next_question': 'departure_residency',
                'question_text': f'Will you remain a tax resident in {departure_country} while in Norway?',
                'question_type': 'boolean',
                'field_name': 'resident_departure_country'
            })
        
        if resident_departure_country:
            return JsonResponse({
                'status': 'complete',
                'outcome': 'double_tax_treaty',
                'title': '⚖️ Double Tax Residency Detected',
                'details': f'You will be a Norwegian tax resident (270+ days in 36 months) AND remain resident in {departure_country}.',
                'recommendation': 'treaty_assessment',
                'treaty_countries': ['Norway', departure_country]
            })
        else:
            return JsonResponse({
                'status': 'complete',
                'outcome': 'norwegian_residency_only',
                'title': '🇳🇴 Norwegian Tax Resident Only',
                'details': f'You will become a Norwegian tax resident ({days_in_norway_36_months} days ≥ 270 in 36 months) and will not remain resident in {departure_country}.'
            })
    else:
        # Limited tax liability only
        return JsonResponse({
            'status': 'complete',
            'outcome': 'limited_tax_liability',
            'title': '🏠 Limited Tax Liability Only',
            'details': f'You will not become a Norwegian tax resident ({days_in_norway_12_months} days < 183, {days_in_norway_36_months} days < 270).'
        })

def handle_leaving_assessment(data):
    """Handle leaving Norway assessment with exact same logic as leaving app"""
    
    # Extract basic info
    income_year = data.get('income_year')
    departure_date = data.get('departure_date')
    destination_country = data.get('destination_country')
    
    # Basic validation
    if not all([income_year, departure_date, destination_country]):
        return JsonResponse({
            'status': 'incomplete',
            'next_question': 'basic_info',
            'message': 'Please provide income year, departure date, and destination country'
        })
    
    # EXACT SAME LOGIC AS LEAVING APP
    # Step 1: Permanent or temporary move?
    stay_permanent = data.get('stay_permanent')
    if stay_permanent is None:
        return JsonResponse({
            'status': 'needs_info',
            'next_question': 'stay_permanent',
            'question_text': 'Is your move abroad permanent?',
            'question_type': 'boolean',
            'field_name': 'stay_permanent'
        })
    
    # FIX: Convert string to boolean if needed
    if isinstance(stay_permanent, str):
        stay_permanent = stay_permanent.lower() == 'true'
    
    if not stay_permanent:
        # Temporary move - Norwegian residency continues
        resident_other_country = data.get('resident_other_country')
        if resident_other_country is None:
            return JsonResponse({
                'status': 'needs_info',
                'next_question': 'other_residency',
                'question_text': f'Will you become a tax resident in {destination_country}?',
                'question_type': 'boolean',
                'field_name': 'resident_other_country'
            })
        
        # FIX: Convert string to boolean if needed
        if isinstance(resident_other_country, str):
            resident_other_country = resident_other_country.lower() == 'true'
        
        if resident_other_country:
            return JsonResponse({
                'status': 'complete',
                'outcome': 'double_tax_treaty',
                'title': '⚖️ Double Tax Residency (Temporary Move)',
                'details': f'Norwegian residency continues (temporary move) AND you become resident in {destination_country}.',
                'recommendation': 'treaty_assessment',
                'treaty_countries': ['Norway', destination_country]
            })
        else:
            return JsonResponse({
                'status': 'complete',
                'outcome': 'continuing_norwegian_residency_single',
                'title': '🇳🇴 Norwegian Tax Residency Continues',
                'details': f'Your Norwegian tax residency continues (temporary move) and you will not become resident in {destination_country}.'
            })
    
    # Permanent move - complex decision tree
    resident_10_years = data.get('resident_10_years')
    if resident_10_years is None:
        return JsonResponse({
            'status': 'needs_info',
            'next_question': 'residency_duration',
            'question_text': 'Have you been a Norwegian tax resident for more than 10 years?',
            'question_type': 'boolean',
            'field_name': 'resident_10_years'
        })
    
    days_in_norway = data.get('days_in_norway')
    if days_in_norway is None:
        return JsonResponse({
            'status': 'needs_info',
            'next_question': 'days_in_norway',
            'question_text': f'How many days will you stay in Norway in {income_year}?',
            'question_type': 'number',
            'field_name': 'days_in_norway'
        })
    
    # Follow the exact leaving app decision tree
    days_in_norway = int(days_in_norway)
    
    if resident_10_years:
        # More than 10 years resident
        if days_in_norway > 61:
            # Continues as resident
            resident_other_country = data.get('resident_other_country')
            if resident_other_country is None:
                return JsonResponse({
                    'status': 'needs_info',
                    'next_question': 'other_residency',
                    'question_text': f'Will you become a tax resident in {destination_country}?',
                    'question_type': 'boolean',
                    'field_name': 'resident_other_country'
                })
            
            if resident_other_country:
                return JsonResponse({
                    'status': 'complete',
                    'outcome': 'double_tax_treaty',
                    'title': '⚖️ Double Tax Residency',
                    'details': f'Norwegian residency continues (>61 days, >10 years) AND you become resident in {destination_country}.',
                    'recommendation': 'treaty_assessment',
                    'treaty_countries': ['Norway', destination_country]
                })
            else:
                return JsonResponse({
                    'status': 'complete',
                    'outcome': 'continuing_norwegian_residency_single',
                    'title': '🇳🇴 Norwegian Tax Residency Continues',
                    'details': f'Norwegian residency continues (>61 days, >10 years) and you will not become resident in {destination_country}.'
                })
        else:
            # ≤61 days - check home access
            access_to_home = data.get('access_to_home')
            if access_to_home is None:
                return JsonResponse({
                    'status': 'needs_info',
                    'next_question': 'home_access',
                    'question_text': 'Will you have access to a home in Norway?',
                    'question_type': 'boolean',
                    'field_name': 'access_to_home'
                })
            
            if access_to_home:
                # Has home access - continues as resident
                resident_other_country = data.get('resident_other_country')
                if resident_other_country is None:
                    return JsonResponse({
                        'status': 'needs_info',
                        'next_question': 'other_residency',
                        'question_text': f'Will you become a tax resident in {destination_country}?',
                        'question_type': 'boolean',
                        'field_name': 'resident_other_country'
                    })
                
                if resident_other_country:
                    return JsonResponse({
                        'status': 'complete',
                        'outcome': 'double_tax_treaty',
                        'title': '⚖️ Double Tax Residency',
                        'details': f'Norwegian residency continues (home access, >10 years) AND you become resident in {destination_country}.',
                        'recommendation': 'treaty_assessment',
                        'treaty_countries': ['Norway', destination_country]
                    })
                else:
                    return JsonResponse({
                        'status': 'complete',
                        'outcome': 'continuing_norwegian_residency_single',
                        'title': '🇳🇴 Norwegian Tax Residency Continues',
                        'details': f'Norwegian residency continues (home access, >10 years) and you will not become resident in {destination_country}.'
                    })
            else:
                # No home access - check 3-year rule
                days_home_three_years = data.get('days_home_three_years')
                if days_home_three_years is None:
                    return JsonResponse({
                        'status': 'needs_info',
                        'next_question': 'three_year_rule',
                        'question_text': 'Will you stay >61 days or have home access in Norway in the 3 years after moving?',
                        'question_type': 'boolean',
                        'field_name': 'days_home_three_years'
                    })
                
                if days_home_three_years:
                    # 3-year connection - continues
                    resident_other_country = data.get('resident_other_country')
                    if resident_other_country is None:
                        return JsonResponse({
                            'status': 'needs_info',
                            'next_question': 'other_residency',
                            'question_text': f'Will you become a tax resident in {destination_country}?',
                            'question_type': 'boolean',
                            'field_name': 'resident_other_country'
                        })
                    
                    if resident_other_country:
                        return JsonResponse({
                            'status': 'complete',
                            'outcome': 'double_tax_treaty',
                            'title': '⚖️ Double Tax Residency',
                            'details': f'Norwegian residency continues (3-year connection, >10 years) AND you become resident in {destination_country}.',
                            'recommendation': 'treaty_assessment',
                            'treaty_countries': ['Norway', destination_country]
                        })
                    else:
                        return JsonResponse({
                            'status': 'complete',
                            'outcome': 'continuing_norwegian_residency_single',
                            'title': '🇳🇴 Norwegian Tax Residency Continues',
                            'details': f'Norwegian residency continues (3-year connection, >10 years) and you will not become resident in {destination_country}.'
                        })
                else:
                    # Residency terminates
                    return JsonResponse({
                        'status': 'complete',
                        'outcome': 'termination_tax_residency',
                        'title': '✅ Norwegian Tax Residency Terminates',
                        'details': f'Your Norwegian tax residency ends (≤61 days, no home access, no 3-year connection, >10 years resident).'
                    })
    else:
        # ≤10 years resident
        if days_in_norway > 61:
            # Continues as resident
            resident_other_country = data.get('resident_other_country')
            if resident_other_country is None:
                return JsonResponse({
                    'status': 'needs_info',
                    'next_question': 'other_residency',
                    'question_text': f'Will you become a tax resident in {destination_country}?',
                    'question_type': 'boolean',
                    'field_name': 'resident_other_country'
                })
            
            if resident_other_country:
                return JsonResponse({
                    'status': 'complete',
                    'outcome': 'double_tax_treaty',
                    'title': '⚖️ Double Tax Residency',
                    'details': f'Norwegian residency continues (>61 days, ≤10 years) AND you become resident in {destination_country}.',
                    'recommendation': 'treaty_assessment',
                    'treaty_countries': ['Norway', destination_country]
                })
            else:
                return JsonResponse({
                    'status': 'complete',
                    'outcome': 'continuing_norwegian_residency_single',
                    'title': '🇳🇴 Norwegian Tax Residency Continues',
                    'details': f'Norwegian residency continues (>61 days, ≤10 years) and you will not become resident in {destination_country}.'
                })
        else:
            # ≤61 days - check home access
            access_to_home = data.get('access_to_home')
            if access_to_home is None:
                return JsonResponse({
                    'status': 'needs_info',
                    'next_question': 'home_access',
                    'question_text': 'Will you have access to a home in Norway?',
                    'question_type': 'boolean',
                    'field_name': 'access_to_home'
                })
            
            if access_to_home:
                # Has home access - continues
                resident_other_country = data.get('resident_other_country')
                if resident_other_country is None:
                    return JsonResponse({
                        'status': 'needs_info',
                        'next_question': 'other_residency',
                        'question_text': f'Will you become a tax resident in {destination_country}?',
                        'question_type': 'boolean',
                        'field_name': 'resident_other_country'
                    })
                
                if resident_other_country:
                    return JsonResponse({
                        'status': 'complete',
                        'outcome': 'double_tax_treaty',
                        'title': '⚖️ Double Tax Residency',
                        'details': f'Norwegian residency continues (home access, ≤10 years) AND you become resident in {destination_country}.',
                        'recommendation': 'treaty_assessment',
                        'treaty_countries': ['Norway', destination_country]
                    })
                else:
                    return JsonResponse({
                        'status': 'complete',
                        'outcome': 'continuing_norwegian_residency_single',
                        'title': '🇳🇴 Norwegian Tax Residency Continues',
                        'details': f'Norwegian residency continues (home access, ≤10 years) and you will not become resident in {destination_country}.'
                    })
            else:
                # Residency terminates
                return JsonResponse({
                    'status': 'complete',
                    'outcome': 'termination_tax_residency',
                    'title': '✅ Norwegian Tax Residency Terminates',
                    'details': f'Your Norwegian tax residency ends (≤61 days, no home access, ≤10 years resident).'
                })

def handle_treaty_assessment(data):
    """Handle treaty assessment with exact same logic as treaty app"""
    
    # Extract countries
    country1 = data.get('country1', 'Norway')
    country2 = data.get('country2')
    
    if not country2:
        return JsonResponse({'error': 'Partner country required for treaty assessment'}, status=400)
    
    # EXACT SAME LOGIC AS TREATY APP - OECD tie-breaker rules
    permanent_home_treaty = data.get('permanent_home_treaty')
    if permanent_home_treaty is None:
        return JsonResponse({
            'status': 'needs_info',
            'next_question': 'permanent_home',
            'question_text': f'In which country do you have a permanent home available?',
            'question_type': 'select',
            'field_name': 'permanent_home_treaty',
            'options': [
                {'value': '', 'label': 'Select...'},
                {'value': 'norway', 'label': 'Norway only'},
                {'value': country2.lower(), 'label': f'{country2} only'},
                {'value': 'both', 'label': 'Both countries'},
                {'value': 'none', 'label': 'Neither country'}
            ]
        })
    
    # Step 1: Permanent Home test
    if permanent_home_treaty == 'norway':
        return JsonResponse({
            'status': 'complete',
            'outcome': 'norway_resident',
            'title': '🇳🇴 Norwegian Tax Resident (Treaty)',
            'details': f'You are deemed a Norwegian tax resident under the Norway-{country2} tax treaty (permanent home in Norway only).',
            'determining_factor': 'Permanent Home'
        })
    elif permanent_home_treaty == country2.lower():
        return JsonResponse({
            'status': 'complete',
            'outcome': 'other_country_resident',
            'title': f'🏠 {country2} Tax Resident (Treaty)',
            'details': f'You are deemed a {country2} tax resident under the Norway-{country2} tax treaty (permanent home in {country2} only).',
            'determining_factor': 'Permanent Home'
        })
    
    # Need to proceed to center of vital interests
    center_of_vital_interests = data.get('center_of_vital_interests')
    if center_of_vital_interests is None:
        return JsonResponse({
            'status': 'needs_info',
            'next_question': 'vital_interests',
            'question_text': f'In which country is your center of vital interests (closest personal and economic relations)?',
            'question_type': 'select',
            'field_name': 'center_of_vital_interests',
            'options': [
                {'value': '', 'label': 'Select...'},
                {'value': 'norway', 'label': 'Norway'},
                {'value': country2.lower(), 'label': country2},
                {'value': 'unclear', 'label': 'Cannot be determined'}
            ]
        })
    
    # Step 2: Center of vital interests test
    if center_of_vital_interests == 'norway':
        return JsonResponse({
            'status': 'complete',
            'outcome': 'norway_resident',
            'title': '🇳🇴 Norwegian Tax Resident (Treaty)',
            'details': f'You are deemed a Norwegian tax resident under the Norway-{country2} tax treaty (center of vital interests in Norway).',
            'determining_factor': 'Center of Vital Interests'
        })
    elif center_of_vital_interests == country2.lower():
        return JsonResponse({
            'status': 'complete',
            'outcome': 'other_country_resident',
            'title': f'🏠 {country2} Tax Resident (Treaty)',
            'details': f'You are deemed a {country2} tax resident under the Norway-{country2} tax treaty (center of vital interests in {country2}).',
            'determining_factor': 'Center of Vital Interests'
        })
    
    # Need to proceed to habitual abode
    habitual_abode = data.get('habitual_abode')
    if habitual_abode is None:
        return JsonResponse({
            'status': 'needs_info',
            'next_question': 'habitual_abode',
            'question_text': f'In which country do you have habitual abode (where you regularly live)?',
            'question_type': 'select',
            'field_name': 'habitual_abode',
            'options': [
                {'value': '', 'label': 'Select...'},
                {'value': 'norway', 'label': 'Norway'},
                {'value': country2.lower(), 'label': country2},
                {'value': 'unclear', 'label': 'Cannot be determined'}
            ]
        })
    
    # Step 3: Habitual abode test
    if habitual_abode == 'norway':
        return JsonResponse({
            'status': 'complete',
            'outcome': 'norway_resident',
            'title': '🇳🇴 Norwegian Tax Resident (Treaty)',
            'details': f'You are deemed a Norwegian tax resident under the Norway-{country2} tax treaty (habitual abode in Norway).',
            'determining_factor': 'Habitual Abode'
        })
    elif habitual_abode == country2.lower():
        return JsonResponse({
            'status': 'complete',
            'outcome': 'other_country_resident',
            'title': f'🏠 {country2} Tax Resident (Treaty)',
            'details': f'You are deemed a {country2} tax resident under the Norway-{country2} tax treaty (habitual abode in {country2}).',
            'determining_factor': 'Habitual Abode'
        })
    
    # Need to proceed to nationality
    nationality = data.get('nationality')
    if nationality is None:
        return JsonResponse({
            'status': 'needs_info',
            'next_question': 'nationality',
            'question_text': f'What is your nationality?',
            'question_type': 'select',
            'field_name': 'nationality',
            'options': [
                {'value': '', 'label': 'Select...'},
                {'value': 'norway', 'label': 'Norwegian'},
                {'value': country2.lower(), 'label': f'{country2}'},
                {'value': 'other', 'label': 'Other nationality'},
                {'value': 'dual', 'label': 'Dual nationality (both countries)'}
            ]
        })
    
    # Step 4: Nationality test
    if nationality == 'norway':
        return JsonResponse({
            'status': 'complete',
            'outcome': 'norway_resident',
            'title': '🇳🇴 Norwegian Tax Resident (Treaty)',
            'details': f'You are deemed a Norwegian tax resident under the Norway-{country2} tax treaty (Norwegian nationality).',
            'determining_factor': 'Nationality'
        })
    elif nationality == country2.lower():
        return JsonResponse({
            'status': 'complete',
            'outcome': 'other_country_resident',
            'title': f'🏠 {country2} Tax Resident (Treaty)',
            'details': f'You are deemed a {country2} tax resident under the Norway-{country2} tax treaty ({country2} nationality).',
            'determining_factor': 'Nationality'
        })
    else:
        # Mutual agreement procedure
        return JsonResponse({
            'status': 'complete',
            'outcome': 'mutual_agreement',
            'title': '⚖️ Mutual Agreement Procedure Required',
            'details': f'The tax treaty tie-breaker rules cannot determine your residency. The case must be resolved through mutual agreement between Norwegian and {country2} tax authorities.',
            'determining_factor': 'Mutual Agreement Procedure'
        })
